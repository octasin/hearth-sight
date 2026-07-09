"""Card image export pipeline — scope detection, entry generation, game rendering."""

import shutil
import psycopg2
from pathlib import Path

from src.infra.logging import setup_logger, ErrorTracker
from src.infra.paths import paths
from src.infra.pg import get_pg_connection_with_retry

from .scope import read_state, determine_scope, detect_changes
from .entries import load_cards, generate_entries
from .render import (
    check_injection, run_injection, split_batches, run_render_loop,
    binary_verify, load_blacklist, save_blacklist,
)


# ── Paths ─────────────────────────────────────────────────────────────────────

PROJECT_ROOT = paths.root()
ARTIFACTS = PROJECT_ROOT / "artifacts"
CARD_IMAGES_DIR = ARTIFACTS / "card_images"
CURRENT_DIR = CARD_IMAGES_DIR / "current"
PREVIOUS_DIR = CARD_IMAGES_DIR / "previous"
IMAGE_STATE = CARD_IMAGES_DIR / "state.toml"
BLACKLIST_PATH = CARD_IMAGES_DIR / "render_blacklist.toml"
CHECKPOINT_PATH = CARD_IMAGES_DIR / "checkpoint.toml"


def main():
    logger = setup_logger("card_image")
    tracker = ErrorTracker(logger)

    conn = _step_get_version(tracker)
    game_root = _step_get_game_path(tracker)

    try:
        version_id, version_name = _get_latest_version(conn)
        scope, prev_version_id = _step_determine_scope(conn, tracker)
        blacklist_entries = load_blacklist(BLACKLIST_PATH, version_name)
        dbf_ids = _step_collect_dbf_ids(conn, version_id, scope, prev_version_id, tracker)
        cards = load_cards(conn, version_id, dbf_ids)
        entries, filtered_bl, filtered_crash = generate_entries(cards, blacklist_entries)

        tracker.info(
            f"Generated {len(entries)} render entries "
            f"(type_blacklisted: {filtered_bl}, crash_blacklisted: {filtered_crash})"
        )

        _step_rotate_dirs(scope, dbf_ids, tracker)

        if entries:
            _step_render(entries, game_root, version_name, tracker, blacklist_entries)
        else:
            tracker.info("No entries to render")

        _step_write_state(version_id, version_name, tracker)

    finally:
        conn.close()

    tracker.summary_and_exit()


# ── Step helpers ──────────────────────────────────────────────────────────────

def _step_get_version(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "card_image 失败", f"PG 连接失败: {e}")
    return conn


def _step_get_game_path(tracker):
    result = paths.game()
    if paths.is_error(result):
        tracker.fatal(
            f"Failed to get game path: {paths.error_message(result)}",
            "card_image 失败",
            f"游戏路径获取失败: {paths.error_message(result)}",
        )
    tracker.info(f"Game root: {result}")
    return result


def _get_latest_version(conn):
    with conn.cursor() as cur:
        cur.execute("SELECT id, version_name FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        if row is None:
            raise RuntimeError("version table is empty — run version pipeline first")
        return row[0], row[1]


def _step_determine_scope(conn, tracker):
    state = read_state(IMAGE_STATE)
    scope, prev_version_id = determine_scope(conn, state, CURRENT_DIR)
    tracker.info(f"Export scope: {scope.upper()}" +
                 (f" (prev_version_id={prev_version_id})" if prev_version_id else ""))
    return scope, prev_version_id


def _step_collect_dbf_ids(conn, version_id, scope, prev_version_id, tracker):
    if scope == "full":
        with conn.cursor() as cur:
            cur.execute(
                "SELECT dbf_id FROM card_raw WHERE version_id = %s ORDER BY dbf_id",
                (version_id,),
            )
            dbf_ids = [row[0] for row in cur.fetchall()]
        tracker.info(f"Full export: {len(dbf_ids)} cards")
        return dbf_ids

    changed = detect_changes(conn, version_id, prev_version_id)
    tracker.info(f"Incremental: {len(changed)} cards changed")

    # Also check for missing PNGs
    with conn.cursor() as cur:
        cur.execute(
            "SELECT dbf_id FROM card_raw WHERE version_id = %s ORDER BY dbf_id",
            (version_id,),
        )
        all_ids = [row[0] for row in cur.fetchall()]

    missing = 0
    for dbf_id in all_ids:
        if dbf_id in changed:
            continue
        png = CURRENT_DIR / f"{dbf_id}.png"
        if not png.exists() or png.stat().st_size == 0:
            changed.add(dbf_id)
            missing += 1

    if missing > 0:
        tracker.info(f"  (including {missing} cards with missing/corrupt PNGs)")

    return changed


def _step_rotate_dirs(scope, dbf_ids, tracker):
    CURRENT_DIR.mkdir(parents=True, exist_ok=True)
    PREVIOUS_DIR.mkdir(parents=True, exist_ok=True)

    if scope == "full":
        for f in CURRENT_DIR.glob("*.png"):
            f.unlink()
        for f in PREVIOUS_DIR.glob("*.png"):
            f.unlink()
        tracker.info("Cleared current/ and previous/ for full export")
    else:
        # Always clear previous/ — it's a diff view, not a version archive
        for f in PREVIOUS_DIR.glob("*.png"):
            f.unlink()

        # Move changed cards from current/ to previous/ for comparison
        moved = 0
        for dbf_id in dbf_ids:
            for suffix in ("", "_bgs", "_hero"):
                src = CURRENT_DIR / f"{dbf_id}{suffix}.png"
                dst = PREVIOUS_DIR / f"{dbf_id}{suffix}.png"
                if src.exists():
                    try:
                        shutil.move(str(src), str(dst))
                        moved += 1
                    except OSError:
                        shutil.copy2(str(src), str(dst))
        if moved > 0:
            tracker.info(f"Moved {moved} PNGs to previous/")


def _step_render(entries, game_root, version_name, tracker, blacklist_entries):
    dll_path = Path(game_root) / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll"

    if not dll_path.exists():
        tracker.fatal(
            f"Assembly-CSharp.dll not found: {dll_path}",
            "card_image 失败",
            f"游戏 DLL 不存在: {dll_path}",
        )

    if not check_injection(dll_path):
        tracker.info("DLL not injected — running injector")
        run_injection(game_root, tracker)
    else:
        tracker.info("DLL already injected — skipping injection")

    batches = split_batches(entries)
    tracker.info(f"Split into {len(batches)} batches: "
                 + ", ".join(f"batch_{i+1}={len(b)}" for i, b in enumerate(batches)))

    total_collected, all_suspects = run_render_loop(
        batches, game_root, CURRENT_DIR, tracker, blacklist_entries,
        checkpoint_path=CHECKPOINT_PATH, version_name=version_name,
    )
    tracker.info(f"Phase 1 complete: {total_collected} PNGs collected")

    if all_suspects:
        tracker.info(f"Phase 2: {len(all_suspects)} suspect cards — running binary verification")
        confirmed, still_suspect = binary_verify(
            all_suspects, game_root, tracker, version_name,
        )

        # Merge into blacklist
        updated = list(blacklist_entries.values())
        existing_cards = {e["cardID"] for e in updated}

        for c in confirmed:
            if c["cardID"] not in existing_cards:
                updated.append(c)
                existing_cards.add(c["cardID"])
            else:
                for e in updated:
                    if e["cardID"] == c["cardID"]:
                        e["status"] = "confirmed"
                        break

        for s in still_suspect:
            if s["cardID"] not in existing_cards:
                updated.append(s)
                existing_cards.add(s["cardID"])

        save_blacklist(BLACKLIST_PATH, updated)

        if confirmed:
            tracker.error(f"Render blacklist: {len(confirmed)} cards confirmed as crash culprits")
        if still_suspect:
            tracker.error(f"{len(still_suspect)} cards still suspect — will retry next run")


def _step_write_state(version_id, version_name, tracker):
    import tomli_w
    from datetime import datetime, timezone

    png_count = len(list(CURRENT_DIR.glob("*.png")))

    state = {
        "current_version": version_id,
        "current_version_name": version_name,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "png_count": png_count,
    }

    CURRENT_DIR.mkdir(parents=True, exist_ok=True)
    with open(IMAGE_STATE, "wb") as f:
        tomli_w.dump(state, f)

    tracker.info(f"Export state written: png_count={png_count}")
