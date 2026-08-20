"""Card image export pipeline — scope detection, entry generation, game rendering."""

import os
import shutil
import time
import subprocess
from datetime import datetime, timezone
import psycopg2
from pathlib import Path

from src.infra.logging import setup_logger, ErrorTracker
from src.infra.paths import paths
from src.infra.pg import get_pg_connection_with_retry
from src.infra.version_check import get_current_version

from src.card_image.entries import load_cards, generate_entries
from src.card_image.render import (
    check_injection, run_injection, split_batches, run_render_loop,
    load_blacklist, load_checkpoint,
)
from src.card_image.regen import read_queue, regenerate, delete_queue

from .scope import read_state, determine_scope, detect_changes


# ── Paths ─────────────────────────────────────────────────────────────────────

PROJECT_ROOT = paths.root()
ARTIFACTS = PROJECT_ROOT / "artifacts"
CARD_IMAGES_DIR = ARTIFACTS / "card_images"
CURRENT_DIR = CARD_IMAGES_DIR / "current"
PREVIOUS_DIR = CARD_IMAGES_DIR / "previous"
STAGING_DIR = CARD_IMAGES_DIR / "staging"
IMAGE_STATE = CARD_IMAGES_DIR / "state.toml"
BLACKLIST_PATH = CARD_IMAGES_DIR / "render_blacklist.toml"
CHECKPOINT_PATH = CARD_IMAGES_DIR / "checkpoint.toml"
REGEN_QUEUE_PATH = CARD_IMAGES_DIR / "regeneration_queue.toml"

# 磁盘阈值下限 (GB)：兜底 card_image 之外的一般 artifacts 写入。动态阈值见 _check_disk_space。
# 覆盖: CARD_IMAGE_MIN_FREE_GB 环境变量（绝对覆盖，优先于计算）。
MIN_FREE_DISK_GB = 10
_FALLBACK_AVG_WEBP = 256 * 1024  # current/ 为空时的均值估计（实测 ~210 KiB/文件，上浮取整）
_DISK_SAFETY = 1.1  # 文件系统开销与并发杂项余量


CARD_IMAGE_LOG_DIR = PROJECT_ROOT / "logs" / "card_image"


def run():
    logger = setup_logger("card_image")
    tracker = ErrorTracker(logger)
    run_id = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

    # Compute version from game files (not PG)
    version_name, core_hash = get_current_version(tracker)

    game_root = step_get_game_path(tracker)
    conn = step_get_version(tracker)

    try:
        started = time.time()
        version_id = _get_version_id(conn, version_name, core_hash, tracker)

        # ── Port freshness 三查（消费端校验，不信任上游顺序）─────────────────
        # 卡图烙入的文本 = card_text zhCN export。三条任一不过即拒绝：
        #   1) card_text_cs 无未移植确认的 C# 差异
        #   2) card_text 有当前版本完整行
        revision = step_check_port_freshness(conn, version_id, tracker)

        # 幂等跳过升级：版本 + 文本指纹都匹配才跳过（防"导出后端口修正重渲"滞留旧图）
        if step_check_complete(version_name, core_hash, revision, tracker,
                               _exit=False):
            tracker.summary_and_exit()

        _check_required_columns(conn, tracker)
        scope, prev_version_id = step_determine_scope(conn, tracker)
        blacklist_dbf_ids = load_blacklist(BLACKLIST_PATH)
        dbf_ids, deleted_ids = step_collect_dbf_ids(conn, version_id, scope, prev_version_id, tracker)
        cards = load_cards(conn, version_id, dbf_ids)
        entries, filtered_type, filtered_blist = generate_entries(cards, blacklist_dbf_ids)

        tracker.info(
            f"Generated {len(entries)} render entries "
            f"(type_blacklisted: {filtered_type}, blist_blacklisted: {filtered_blist})"
        )

        _check_disk_space(tracker, len(entries))

        step_prepare_staging(version_name, core_hash, scope, tracker)

        if entries:
            result = step_render(entries, game_root, version_name, core_hash, scope,
                                 tracker, run_id=run_id)
            step_finalize_dirs(dbf_ids, deleted_ids, tracker, version_name=version_name)
        else:
            from src.card_image.render import RenderResult
            tracker.info("No entries to render")
            result = RenderResult(0, [], 0)

        step_process_regeneration_queue(scope, dbf_ids, tracker)

        step_write_state(version_name, core_hash, tracker, text_revision_value=revision)
        _write_run_summary(version_name, core_hash, scope, run_id, entries,
                           dbf_ids, deleted_ids, result, time.time() - started, tracker)

    finally:
        conn.close()

    tracker.summary_and_exit()


# ── Step helpers ──────────────────────────────────────────────────────────────

def step_get_version(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "card_image 失败", f"PG 连接失败: {e}")
    return conn


def step_get_game_path(tracker):
    result = paths.game()
    if paths.is_error(result):
        tracker.fatal(
            f"Failed to get game path: {paths.error_message(result)}",
            "card_image 失败",
            f"游戏路径获取失败: {paths.error_message(result)}",
        )
    tracker.info(f"Game root: {result}")
    return result


def step_check_complete(version_name, core_hash, text_revision_value, tracker,
                        _exit=True):
    """Skip if state.toml version + core_hash + text_revision all match.

    text_revision is the fingerprint of card_text zhCN export at export time —
    a mismatch means the text was re-rendered (e.g. port fix) after these images
    were baked, and skipping would leave stale text on the card faces forever.
    Returns True when complete (and exits, unless _exit=False).
    """
    state = read_state(IMAGE_STATE)
    if (
        state is not None
        and state.get("version_name") == version_name
        and state.get("core_hash") == core_hash
        and state.get("text_revision") == text_revision_value
    ):
        tracker.info(f"Already exported — version_name={version_name} core_hash={core_hash}")
        if _exit:
            tracker.summary_and_exit()
        return True
    if (
        state is not None
        and state.get("version_name") == version_name
        and state.get("core_hash") == core_hash
        and state.get("text_revision") != text_revision_value
    ):
        tracker.info("Export exists but card_text changed since — re-export required")
    return False


def step_check_port_freshness(conn, version_id, tracker):
    """消费端三查：C# 无欠账 + card_text 有行；返回 text_revision."""
    from src.pipeline.card_text.freshness import (
        card_text_row_count, pending_changes, text_revision)

    has_pending, changed = pending_changes()
    if has_pending:
        tracker.fatal(
            "card_text 端口欠账未清 — 卡图将烙入过期文本，拒绝导出。\n"
            f"  pending: {', '.join(changed)}\n"
            "先完成 card_text（人工移植 + builder_coverage 确认）。",
            "card_image 失败", "card_text 端口未确认——先运行 card_text 管道",
        )
    rows = card_text_row_count(conn, version_id)
    if rows == 0:
        tracker.fatal(
            "card_text 当前版本无数据 — 卡图将退回游戏原始文本（与管线文本不一致）。",
            "card_image 失败", "card_text 尚未渲染当前版本",
        )
    revision = text_revision(conn, version_id)
    tracker.info(f"Port fresh — card_text rows={rows}, text_revision={revision[:8] if revision else None}")
    return revision


def _get_version_id(conn, version_name, core_hash, tracker):
    """Look up version_id from PG by version_name + core_hash."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id FROM version WHERE version_name = %s AND core_hash = %s ORDER BY id DESC LIMIT 1",
            (version_name, core_hash),
        )
        row = cur.fetchone()
        if row is None:
            tracker.fatal("No version row — run version pipeline first",
                          "card_image 失败", "version 表为空，请先运行 version 管道")
        return row[0]


def _check_required_columns(conn, tracker):
    """Verify dynamic columns needed by card_image exist in card_asset_data."""
    with conn.cursor() as cur:
        cur.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_name = 'card_asset_data'
              AND column_name IN ('m_name', 'm_noteminiguid')
        """)
        existing = {r[0] for r in cur.fetchall()}
        for col in ("m_name", "m_noteminiguid"):
            if col not in existing:
                tracker.fatal(
                    f"Required column '{col}' not found in card_asset_data — CARD asset schema has changed",
                    "card_image 失败",
                    f"card_asset_data 缺少必要列 '{col}'，CARD asset 结构异常",
                )


def step_determine_scope(conn, tracker):
    state = read_state(IMAGE_STATE)
    scope, prev_version_id = determine_scope(conn, state, CURRENT_DIR)
    tracker.info(f"Export scope: {scope.upper()}" +
                 (f" (prev_version_id={prev_version_id})" if prev_version_id else ""))
    return scope, prev_version_id


def step_collect_dbf_ids(conn, version_id, scope, prev_version_id, tracker):
    if scope == "full":
        with conn.cursor() as cur:
            cur.execute(
                "SELECT m_id FROM card_asset_data WHERE version_id = %s ORDER BY m_id",
                (version_id,),
            )
            dbf_ids = [row[0] for row in cur.fetchall()]
        # 全量语境（state 丢失 / current 空 / PG 单版本）无可靠 prev_version 可比，
        # 以 current/ 磁盘实况为基准：现存文件里不在新版卡集的 dbf 即游戏已删卡，
        # 并入 deleted 走 finalize 既有链（previous/ 留档 + current/ 无条件移除）。
        file_dbfs = set()
        for p in CURRENT_DIR.glob("*.webp"):
            base = p.name.split("_", 1)[0]
            if base.isdigit():
                file_dbfs.add(int(base))
        deleted = file_dbfs - set(dbf_ids)
        tracker.info(f"Full export: {len(dbf_ids)} cards")
        if deleted:
            tracker.info(f"  (including {len(deleted)} stale images of removed cards)")
        return dbf_ids, deleted

    changed = detect_changes(conn, version_id, prev_version_id)
    sorted_ids = sorted(changed)
    tracker.info(f"Incremental: {len(changed)} cards changed: {sorted_ids}")

    # Detect deleted cards (old version has them, new version doesn't)
    with conn.cursor() as cur:
        cur.execute("""
            SELECT m_id FROM card_asset_data WHERE version_id = %s
            EXCEPT
            SELECT m_id FROM card_asset_data WHERE version_id = %s
        """, (prev_version_id, version_id))
        deleted = {row[0] for row in cur.fetchall()}
    if deleted:
        tracker.info(f"  (including {len(deleted)} deleted cards)")

    return changed, deleted


def step_prepare_staging(version_name, core_hash, scope, tracker):
    """Prepare staging/ for rendering.

    Checks checkpoint metadata — if version_name + core_hash + scope all match,
    this is a resume: copy completed batch WebP files from current/ to staging/
    (so finalize can safely swap current/ → previous/ → staging/ → current/).
    Otherwise clean slate.
    """
    CURRENT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIOUS_DIR.mkdir(parents=True, exist_ok=True)

    ck = load_checkpoint(CHECKPOINT_PATH, version_name, core_hash, scope)
    if ck and ck.get("completed"):
        # Resume: staging/ already holds completed batches' outputs and stays put.
        # No full current→staging copy — unchanged cards' images remain in current/
        # (finalize never touches them), so the copy was pure IO waste.
        tracker.info(f"Resuming: {len(ck['completed'])} batches already completed — "
                     f"staging/ keeps their outputs; current/ untouched")
    else:
        if STAGING_DIR.exists():
            for f in STAGING_DIR.glob("*.webp"):
                f.unlink()
        STAGING_DIR.mkdir(parents=True, exist_ok=True)


def step_finalize_dirs(dbf_ids, deleted_ids, tracker, version_name=None):
    """Move images into place after all batches complete.

    Crash-safe ordering — old-version images are irreplaceable once the game
    updates, so current/ must never lose them mid-finish:
      1. previous/ rebuild for THIS transition (transition marker in
         previous/_transition.toml): a crash-rerun of the same transition keeps
         the already-copied true old images; a new transition clears and recopies.
      2. COPY old current → previous (copy, not move — current stays complete).
      3. MOVE staging → current (overwrites changed cards' old files).
      4. DELETE deleted cards' files from current/ (no new version exists).
    """
    old_set = set(dbf_ids) | deleted_ids
    marker = PREVIOUS_DIR / "_transition.toml"
    same_transition = False
    if version_name and marker.exists():
        try:
            import tomllib
            with open(marker, "rb") as f:
                same_transition = tomllib.load(f).get("version_name") == version_name
        except (OSError, tomllib.TOMLDecodeError):
            same_transition = False

    if not same_transition:
        # Clear previous/ (diff view, not an archive) — safe: current/ is intact
        for f in PREVIOUS_DIR.glob("*.webp"):
            f.unlink()

    # Copy old versions current → previous; skip existing copies (a same-transition
    # rerun must not overwrite the true old image with an already-replaced new one)
    copied = 0
    for dbf_id in old_set:
        for suffix in ("", "_bgs", "_hero"):
            src = CURRENT_DIR / f"{dbf_id}{suffix}.webp"
            dst = PREVIOUS_DIR / f"{dbf_id}{suffix}.webp"
            if src.exists() and not dst.exists():
                try:
                    shutil.copy2(str(src), str(dst))
                    copied += 1
                except OSError as e:
                    tracker.error(f"Failed to copy {src.name} to previous/: {e}")
    if copied > 0:
        tracker.info(f"Copied {copied} old images to previous/")

    if version_name:
        import tomli_w
        tmp = marker.with_suffix(".tmp")
        with open(tmp, "wb") as f:
            tomli_w.dump({"version_name": version_name}, f)
        os.replace(tmp, marker)

    # Move staging/ → current/
    count = 0
    moved_stems = set()
    for f in STAGING_DIR.glob("*.webp"):
        dst = CURRENT_DIR / f.name
        try:
            shutil.move(str(f), str(dst))
            moved_stems.add(f.stem)
            count += 1
        except OSError:
            shutil.copy2(str(f), str(dst))
            moved_stems.add(f.stem)
            count += 1
    if count > 0:
        tracker.info(f"Moved {count} new images from staging/ to current/")

    # Changed cards: variants the new version no longer produces must leave
    # current/ (their old copies live in previous/) — keeps current/ exactly
    # the new version's image set. Only applies to cards THIS call actually
    # delivered files for; a crash-rerun with empty staging must not treat
    # already-moved new images as stale.
    stale_removed = 0
    for dbf_id in dbf_ids:
        delivered = any(f"{dbf_id}{s}" in moved_stems for s in ("", "_bgs", "_hero"))
        if not delivered:
            continue
        for suffix in ("", "_bgs", "_hero"):
            stem = f"{dbf_id}{suffix}"
            p = CURRENT_DIR / f"{stem}.webp"
            if p.exists() and stem not in moved_stems:
                try:
                    p.unlink()
                    stale_removed += 1
                except OSError as e:
                    tracker.error(f"Failed to remove stale variant {stem}: {e}")
    if stale_removed > 0:
        tracker.info(f"Removed {stale_removed} stale variants of changed cards")

    # Deleted cards leave current/ (their old image lives on in previous/)
    removed = 0
    for dbf_id in deleted_ids:
        for suffix in ("", "_bgs", "_hero"):
            p = CURRENT_DIR / f"{dbf_id}{suffix}.webp"
            if p.exists():
                try:
                    p.unlink()
                    removed += 1
                except OSError as e:
                    tracker.error(f"Failed to remove deleted card image {p.name}: {e}")
    if removed > 0:
        tracker.info(f"Removed {removed} deleted-card images from current/")

    # Clean up staging/
    try:
        STAGING_DIR.rmdir()
    except OSError:
        pass


def step_render(entries, game_root, version_name, core_hash, scope, tracker, run_id=None):
    dll_path = Path(game_root) / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll"

    if not dll_path.exists():
        tracker.fatal(
            f"Assembly-CSharp.dll not found: {dll_path}",
            "card_image 失败",
            f"游戏 DLL 不存在: {dll_path}",
        )

    try:
        already_injected = check_injection(dll_path)
    except (subprocess.TimeoutExpired, OSError) as e:
        tracker.fatal(
            f"Failed to check injection status: {e}",
            "card_image 失败",
            f"注入状态检查失败: {e}",
        )

    if not already_injected:
        tracker.info("DLL not injected — running injector")
        run_injection(game_root, tracker)
    else:
        tracker.info("DLL already injected — skipping injection")

    batches = split_batches(entries)
    tracker.info(f"Split into {len(batches)} batches: "
                 + ", ".join(f"batch_{i+1}={len(b)}" for i, b in enumerate(batches)))

    result = run_render_loop(
        batches, game_root, STAGING_DIR, tracker,
        checkpoint_path=CHECKPOINT_PATH, version_name=version_name,
        core_hash=core_hash, scope=scope, run_id=run_id,
    )
    tracker.info(f"Render complete: {result.collected} images collected")
    return result


def _write_run_summary(version_name, core_hash, scope, run_id, entries,
                       dbf_ids, deleted_ids, result, duration_s, tracker):
    """Append-only per-run record: artifacts/card_images/runs/<version>_<run>.toml.

    state.toml is the mutable 'current pointer'; this is the durable history —
    missing lists and crash evidence pointers survive checkpoint deletion and
    pipeline-log rotation.
    """
    import tomli_w

    runs_dir = CARD_IMAGES_DIR / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    summary = {
        "version_name": version_name,
        "core_hash": core_hash,
        "scope": scope,
        "run_id": run_id,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "duration_s": round(duration_s, 1),
        "entries": len(entries),
        "dbf_ids": len(dbf_ids),
        "deleted_ids": len(deleted_ids),
        "collected": result.collected,
        "missing": sorted(result.missing),
        "crash_rendering": result.rendering,
        "webp_count": len(list(CURRENT_DIR.glob("*.webp"))),
        "evidence_dir": f"logs/card_image/v{version_name}/{run_id}",
    }
    dest = runs_dir / f"{version_name}_{run_id}.toml"
    tmp = dest.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        tomli_w.dump(summary, f)
    os.replace(tmp, dest)
    tracker.info(f"Run summary written → {dest.relative_to(paths.root())}"
                 f" (missing={len(result.missing)}, crash_rendering={result.rendering})")


def step_write_state(version_name, core_hash, tracker, text_revision_value=None):
    import tomli_w

    webp_count = len(list(CURRENT_DIR.glob("*.webp")))

    state = {
        "version_name": version_name,
        "core_hash": core_hash,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "webp_count": webp_count,
        "text_revision": text_revision_value or "",
    }

    CURRENT_DIR.mkdir(parents=True, exist_ok=True)
    tmp = IMAGE_STATE.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        tomli_w.dump(state, f)
    os.replace(tmp, IMAGE_STATE)

    tracker.info(f"Export state written: webp_count={webp_count}")


def step_process_regeneration_queue(scope, dbf_ids, tracker):
    """Process regeneration_queue.toml after normal rendering completes.

    Full: delete queue file. Incremental: render queued cards not already
    covered by this pipeline run, then clear the queue.
    """
    if scope == "full":
        delete_queue()
        tracker.info("Full export — regeneration queue deleted")
        return

    # incremental
    queue_ids = read_queue()
    if not queue_ids:
        return

    pending = queue_ids - set(dbf_ids)
    if pending:
        tracker.info(f"Regeneration queue: {len(pending)} cards to process")
        regenerate(list(pending), tracker=tracker)
    else:
        tracker.info(f"Regeneration queue: all {len(queue_ids)} cards already in this pipeline run")

    # Clear queue (regen.py clear_queue)
    from src.card_image.regen import clear_queue
    clear_queue()
    tracker.info("Regeneration queue cleared")



def _check_disk_space(tracker, n_entries):
    """Fatal if free space can't cover this run's transient peak.

    Peak free-space demand = staging(本批 entries) + previous 变更集副本(同量) +
    v<version> 归档(全套)——旧 current 在 finalize 期间全程在场但不新增占用。
    全套字节数实测自 current/（全套镜像）；为空时以 entries × 兜底均值估计
    （首次全量导出：entries 即全套）。
    """
    usage = shutil.disk_usage(ARTIFACTS)

    full_bytes = n_files = 0
    for f in CURRENT_DIR.glob("*.webp"):
        try:
            full_bytes += f.stat().st_size
            n_files += 1
        except OSError:
            pass
    avg = full_bytes // n_files if n_files else _FALLBACK_AVG_WEBP
    if not n_files:
        full_bytes = n_entries * avg

    need_gb = _DISK_SAFETY * (2 * n_entries * avg + full_bytes) / (1024 ** 3)
    env = os.environ.get("CARD_IMAGE_MIN_FREE_GB")
    threshold_gb = float(env) if env else max(MIN_FREE_DISK_GB, need_gb)

    free_gb = usage.free / (1024 ** 3)
    if free_gb < threshold_gb:
        tracker.fatal(
            f"Disk space insufficient: {free_gb:.1f} GB free on {ARTIFACTS.drive}, "
            f"need at least {threshold_gb:.1f} GB",
            "card_image 失败",
            f"磁盘空间不足：{ARTIFACTS.drive} 剩余 {free_gb:.1f} GB，需要至少 {threshold_gb:.1f} GB",
        )
    tracker.info(
        f"Disk check OK — {free_gb:.1f} GB free on {ARTIFACTS.drive}, "
        f"threshold {threshold_gb:.1f} GB "
        f"(entries={n_entries}, full-set {full_bytes / (1024 ** 3):.1f} GB)"
    )
