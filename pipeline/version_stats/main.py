"""version_stats pipeline — precompute card counts per version.

Incremental: finds versions in card_asset_data not yet in version_stats,
INSERTs only those. Existing data is never touched.
"""

import psycopg2

from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import (
    get_pg_connection_with_retry,
    ensure_pipeline_meta,
    pipeline_meta_is_fresh,
    upsert_pipeline_meta,
)

DDL = """
    CREATE TABLE IF NOT EXISTS version_stats (
        version_id  INTEGER PRIMARY KEY REFERENCES version(id),
        card_count  INTEGER NOT NULL
    )
"""


def run():
    logger = setup_logger("version_stats")
    tracker = ErrorTracker(logger)
    tracker.info("version_stats pipeline started")

    conn = step_connect(tracker)
    version_name, core_hash = step_get_version(conn, tracker)
    if step_check_version(conn, version_name, core_hash, tracker):
        conn.close()
        tracker.info("version_stats is up to date — skipping")
        return

    missing = step_find_missing_versions(conn, tracker)
    if missing:
        step_write(conn, missing, tracker)
    else:
        tracker.info("No new versions to process")

    step_write_meta(conn, version_name, core_hash, tracker)
    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection + DDL ──────────────────────────────────────────────

def step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "version_stats 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute(DDL)
    conn.commit()
    ensure_pipeline_meta(conn)
    return conn


# ── Step 2: version lookup ───────────────────────────────────────────────────

def step_get_version(conn, tracker):
    tracker.info("Looking up latest version...")
    with conn.cursor() as cur:
        cur.execute("SELECT version_name, core_hash FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()

    if row is None:
        tracker.fatal("No version row — run version pipeline first",
                      "version_stats 失败", "version 表为空，请先运行 version 管道")

    version_name, core_hash = row
    tracker.info(f"Version: {version_name} ({core_hash})")
    return version_name, core_hash


# ── Step 2b: version check ────────────────────────────────────────────────────

def step_check_version(conn, version_name, core_hash, tracker):
    """Check if version_stats is already up to date. Returns True to skip."""
    if pipeline_meta_is_fresh(conn, "version_stats", version_name, core_hash):
        tracker.info(f"version_stats already up to date ({version_name} / {core_hash})")
        return True
    tracker.info(f"version_stats: will refresh ({version_name} / {core_hash})")
    return False


# ── Step 3: find missing versions ─────────────────────────────────────────────

def step_find_missing_versions(conn, tracker):
    """Find version_ids present in card_asset_data but not yet in version_stats."""
    tracker.info("Finding missing versions...")
    with conn.cursor() as cur:
        cur.execute("""
            SELECT cad.version_id
            FROM card_asset_data cad
            WHERE cad.version_id NOT IN (
                SELECT version_id FROM version_stats
            )
            GROUP BY cad.version_id
            ORDER BY cad.version_id
        """)
        missing = [row[0] for row in cur.fetchall()]

    if missing:
        tracker.info(f"Found {len(missing)} missing version(s): {missing[0]} — {missing[-1]}")
    else:
        tracker.info("All versions already present in version_stats")
    return missing


# ── Step 4: INSERT ────────────────────────────────────────────────────────────

def step_write(conn, missing, tracker):
    tracker.info(f"Inserting version_stats for {len(missing)} version(s)...")

    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO version_stats (version_id, card_count)
                SELECT cad.version_id, COUNT(*)
                FROM card_asset_data cad
                WHERE cad.version_id = ANY(%s)
                GROUP BY cad.version_id
            """, (missing,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    # Verify: current version must have a row
    with conn.cursor() as cur:
        cur.execute("""
            SELECT card_count FROM version_stats
            WHERE version_id = (SELECT MAX(id) FROM version)
        """)
        row = cur.fetchone()

    if row is None:
        tracker.fatal("version_stats has no row for current version — "
                      "card_asset_data should not be empty for the latest version",
                      "version_stats 失败", "当前版本写入后为空，请检查 card_asset_data 表")

    tracker.info(f"Current version card_count: {row[0]}")


# ── Step 5: write pipeline_meta ──────────────────────────────────────────────

def step_write_meta(conn, version_name, core_hash, tracker):
    tracker.info("Writing pipeline_meta...")
    upsert_pipeline_meta(conn, "version_stats", version_name, core_hash)
    tracker.info("pipeline_meta updated for version_stats")
