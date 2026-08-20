"""Card image regeneration — render specific cards directly to current/."""

import logging
import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

from src.infra.logging import setup_logger, ErrorTracker
from src.infra.paths import paths
from src.infra.pg import get_pg_connection_with_retry

from .entries import load_cards, generate_entries
from .render import (
    check_injection, run_injection, split_batches, run_render_loop,
)

_log = logging.getLogger(__name__)

ARTIFACTS = paths.root() / "artifacts"
CARD_IMAGES_DIR = ARTIFACTS / "card_images"
CURRENT_DIR = CARD_IMAGES_DIR / "current"
STAGING_DIR = CARD_IMAGES_DIR / "staging"
QUEUE_PATH = CARD_IMAGES_DIR / "regeneration_queue.toml"


def regenerate(dbf_ids, *, tracker=None):
    """Render specific dbf_ids and place WebP files directly into current/.

    Does NOT check scope, update state.toml, touch previous/, or use checkpoint.
    Does NOT apply render_blacklist — caller explicitly chose these cards.

    Returns total collected count.
    """
    if not dbf_ids:
        _log.info("No dbf_ids provided — nothing to regenerate")
        return 0

    if tracker is None:
        logger = setup_logger("card_image_regen")
        tracker = ErrorTracker(logger)

    started = time.time()
    run_id = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    tracker.info(f"Regenerating {len(dbf_ids)} cards: {sorted(dbf_ids)[:20]}{'...' if len(dbf_ids) > 20 else ''}")

    game_root = _get_game_root(tracker)
    conn = _get_pg_connection(tracker)

    try:
        version_id, version_name, core_hash_value = _get_current_version(conn, tracker)

        # 核心一致性：regen 烙的图必须来自与 PG 版本行相同的核心。core_hash 的语义
        # 就是防"版本号一致但核心不同"（version 表唯一键 = version_name + core_hash）——
        # 游戏静默更新而 version 管线未跑时，regen 会把新核心的图烙进旧版本名下。
        from src.infra.core_hash import core_hash as _core_hash_mod
        live_hash = _core_hash_mod.compute()
        if _core_hash_mod.is_error(live_hash):
            tracker.fatal(
                f"Failed to compute core_hash: {_core_hash_mod.error_message(live_hash)}",
                "regen 失败",
                f"无法计算 core_hash: {_core_hash_mod.error_message(live_hash)}",
            )
        if live_hash != core_hash_value:
            tracker.fatal(
                f"Game core_hash {live_hash} != PG version row {core_hash_value} "
                f"— game updated since version pipeline ran?",
                "regen 失败",
                f"游戏核心与 PG 版本行不一致（{live_hash} ≠ {core_hash_value}）"
                "——先运行 version 管线",
            )

        # Port freshness（与管线步同一不变量：regen 烙的文本必须是已确认端口的输出）
        from src.pipeline.card_text.freshness import (
            card_text_row_count, pending_changes)
        has_pending, changed = pending_changes()
        if has_pending:
            tracker.fatal(
                "card_text 端口欠账未清 — regen 将烙入过期文本，拒绝渲染。\n"
                f"  pending: {', '.join(changed)}",
                "regen 失败", "card_text 端口未确认——先运行 card_text 管道",
            )
        if card_text_row_count(conn, version_id) == 0:
            tracker.fatal(
                "card_text 当前版本无数据 — regen 将退回游戏原始文本。",
                "regen 失败", "card_text 尚未渲染当前版本",
            )

        cards = load_cards(conn, version_id, dbf_ids)

        loaded_ids = {c.dbf_id for c in cards}
        skipped = [d for d in dbf_ids if d not in loaded_ids]
        if skipped:
            tracker.info(f"Skipped {len(skipped)} not found in PG: {sorted(skipped)}")

        if not cards:
            tracker.info("No cards to render after loading")
            return 0

        # Regen does not apply render_blacklist
        entries, filtered_type, _ = generate_entries(cards, blacklist_dbf_ids=set())
        if filtered_type:
            tracker.info(f"Type-blacklisted: {filtered_type}")
        tracker.info(f"Generated {len(entries)} render entries")

        dll_path = Path(game_root) / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll"
        if not dll_path.exists():
            tracker.fatal(
                f"Assembly-CSharp.dll not found: {dll_path}",
                "card_image 失败",
                f"游戏 DLL 不存在: {dll_path}",
            )

        already_injected = check_injection(dll_path)
        if not already_injected:
            tracker.info("DLL not injected — running injector")
            run_injection(game_root, tracker)
        else:
            tracker.info("DLL already injected — skipping injection")

        STAGING_DIR.mkdir(parents=True, exist_ok=True)

        batches = split_batches(entries)
        tracker.info(f"Split into {len(batches)} batch(es): "
                     + ", ".join(f"batch_{i + 1}={len(b)}" for i, b in enumerate(batches)))

        result = run_render_loop(
            batches, game_root, STAGING_DIR, tracker,
            checkpoint_path=None,  # no checkpoint for manual regen
            version_name=version_name, core_hash=core_hash_value, scope=None,
            run_id=run_id,
        )
        tracker.info(f"Render complete: {result.collected} images collected")

        # Move from staging/ to current/, overwriting existing
        moved = 0
        CURRENT_DIR.mkdir(parents=True, exist_ok=True)
        for f in list(STAGING_DIR.glob("*.webp")):
            dst = CURRENT_DIR / f.name
            try:
                shutil.move(str(f), str(dst))
                moved += 1
            except OSError:
                shutil.copy2(str(f), str(dst))
        tracker.info(f"Moved {moved} images from staging/ to current/")

        # Cleanup staging/
        try:
            STAGING_DIR.rmdir()
        except OSError:
            pass

        _write_regen_summary(version_name, core_hash_value, run_id,
                             requested=len(dbf_ids),
                             skipped=len(skipped), entries=len(entries),
                             result=result, moved=moved,
                             duration_s=time.time() - started, tracker=tracker)
        return result.collected

    finally:
        conn.close()


def _write_regen_summary(version_name, core_hash_value, run_id, *, requested,
                         skipped, entries, result, moved, duration_s, tracker):
    """Append regen run record to the same archive as pipeline runs:
    artifacts/card_images/runs/<version>_<run>.toml, scope="regen" —
    evidence_dir and the forensic tree share this run_id.
    """
    import tomli_w

    runs_dir = CARD_IMAGES_DIR / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "version_name": version_name,
        "core_hash": core_hash_value,
        "scope": "regen",
        "run_id": run_id,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "duration_s": round(duration_s, 1),
        "requested": requested,
        "skipped": skipped,
        "entries": entries,
        "collected": result.collected,
        "missing": sorted(result.missing),
        "crash_rendering": result.rendering,
        "moved": moved,
        "webp_count": len(list(CURRENT_DIR.glob("*.webp"))),
        "evidence_dir": f"logs/card_image/v{version_name}/{run_id}",
    }
    dest = runs_dir / f"{version_name}_{run_id}.toml"
    tmp = dest.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        tomli_w.dump(summary, f)
    os.replace(tmp, dest)
    tracker.info(f"Regen summary written → {dest.relative_to(CARD_IMAGES_DIR.parent)}"
                 f" (collected={result.collected}, missing={len(result.missing)}, moved={moved})")


def read_queue():
    """Read regeneration_queue.toml, return set of dbf_ids."""
    import tomllib
    try:
        with open(QUEUE_PATH, "rb") as f:
            data = tomllib.load(f)
        return set(data.get("ids", []))
    except (FileNotFoundError, tomllib.TOMLDecodeError, OSError):
        return set()


def clear_queue():
    """Reset regeneration_queue.toml to empty ids list."""
    import tomli_w
    QUEUE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(QUEUE_PATH, "wb") as f:
        tomli_w.dump({"ids": []}, f)


def delete_queue():
    """Delete regeneration_queue.toml file entirely."""
    try:
        QUEUE_PATH.unlink()
    except FileNotFoundError:
        pass


def _get_game_root(tracker):
    result = paths.game()
    if paths.is_error(result):
        tracker.fatal(
            f"Failed to get game path: {paths.error_message(result)}",
            "card_image 失败",
            f"游戏路径获取失败: {paths.error_message(result)}",
        )
    return result


def _get_pg_connection(tracker):
    import psycopg2
    try:
        return get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(
            f"PG connection failed: {e}",
            "card_image 失败",
            f"PG 连接失败: {e}",
        )


def _get_current_version(conn, tracker):
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id, version_name, core_hash FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        if row is None:
            tracker.fatal(
                "No version row — run version pipeline first",
                "card_image 失败",
                "version 表为空，请先运行 version 管道",
            )
        return row[0], row[1], row[2]
