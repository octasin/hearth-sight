"""tag_version_count pipeline — precompute tag card counts per version.

Incremental: finds versions in card_tag not yet in tag_version_count,
INSERTs only those. Existing data is never touched.
"""

import psycopg2
from psycopg2.extras import execute_values

from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import (
    get_pg_connection_with_retry,
    ensure_pipeline_meta,
    pipeline_meta_is_fresh,
    upsert_pipeline_meta,
)

DDL = """
    CREATE TABLE IF NOT EXISTS tag_version_count (
        tag_id         INTEGER NOT NULL,
        version_id     INTEGER NOT NULL REFERENCES version(id),
        card_count     INTEGER NOT NULL,
        non_zero_count INTEGER NOT NULL,
        eq1_count      INTEGER NOT NULL,
        distinct_count INTEGER NOT NULL,
        PRIMARY KEY (tag_id, version_id)
    )
"""


def run():
    logger = setup_logger("tag_version_count")
    tracker = ErrorTracker(logger)
    tracker.info("tag_version_count pipeline started")

    conn = step_connect(tracker)
    version_name, core_hash = step_get_version(conn, tracker)
    if step_check_version(conn, version_name, core_hash, tracker):
        conn.close()
        tracker.info("tag_version_count is up to date — skipping")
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
        tracker.fatal(f"PG connection failed: {e}", "tag_version_count 失败", f"PG 连接失败: {e}")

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
                      "tag_version_count 失败", "version 表为空，请先运行 version 管道")

    version_name, core_hash = row
    tracker.info(f"Version: {version_name} ({core_hash})")
    return version_name, core_hash


# ── Step 2b: version check ────────────────────────────────────────────────────

def step_check_version(conn, version_name, core_hash, tracker):
    """Check if tag_version_count is already up to date. Returns True to skip."""
    if pipeline_meta_is_fresh(conn, "tag_version_count", version_name, core_hash):
        tracker.info(f"tag_version_count already up to date ({version_name} / {core_hash})")
        return True
    tracker.info(f"tag_version_count: will refresh ({version_name} / {core_hash})")
    return False


# ── Step 3: find missing versions ─────────────────────────────────────────────

def step_find_missing_versions(conn, tracker):
    """Find version_ids present in card_tag but not yet in tag_version_count."""
    tracker.info("Finding missing versions...")
    with conn.cursor() as cur:
        cur.execute("""
            SELECT DISTINCT ct.version_id
            FROM card_tag ct
            WHERE ct.version_id NOT IN (
                SELECT version_id FROM tag_version_count
            )
            ORDER BY ct.version_id
        """)
        missing = [row[0] for row in cur.fetchall()]

    if missing:
        tracker.info(f"Found {len(missing)} missing version(s): {missing[0]} — {missing[-1]}")
    else:
        tracker.info("All versions already present in tag_version_count")
    return missing


# ── Step 4: INSERT ────────────────────────────────────────────────────────────

def step_write(conn, missing, tracker):
    tracker.info(f"Inserting tag_version_count for {len(missing)} version(s)...")

    try:
        with conn.cursor() as cur:
            execute_values(cur, """
                INSERT INTO tag_version_count
                    (tag_id, version_id, card_count, non_zero_count, eq1_count, distinct_count)
                VALUES %s
            """, [
                (tag_id, version_id, card_count, non_zero_count, eq1_count, distinct_count)
                for tag_id, version_id, card_count, non_zero_count, eq1_count, distinct_count
                in _aggregate(conn, missing, tracker)
            ])
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    # Verify: current version must have rows
    with conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*) FROM tag_version_count
            WHERE version_id = (SELECT MAX(id) FROM version)
        """)
        count = cur.fetchone()[0]

    if count == 0:
        tracker.fatal("tag_version_count has no rows for current version — "
                      "card_tag should not be empty for the latest version",
                      "tag_version_count 失败", "当前版本写入后为空，请检查 card_tag 表")

    tracker.info(f"Written {count} rows for current version")


def _aggregate(conn, missing, tracker):
    """Run the aggregation query for the given version_ids."""
    tracker.info(f"Aggregating card_tag for {len(missing)} version(s)...")
    with conn.cursor() as cur:
        cur.execute("""
            SELECT ct.tag_id, ct.version_id,
                   COUNT(*),
                   COUNT(*) FILTER (WHERE ct.origin_value != 0),
                   COUNT(*) FILTER (WHERE ct.origin_value = 1),
                   COUNT(DISTINCT ct.origin_value)
            FROM card_tag ct
            WHERE ct.version_id = ANY(%s)
            GROUP BY ct.tag_id, ct.version_id
        """, (missing,))
        rows = cur.fetchall()

    tracker.info(f"Aggregated {len(rows)} (tag, version) pairs")
    return rows


# ── Step 5: write pipeline_meta ──────────────────────────────────────────────

def step_write_meta(conn, version_name, core_hash, tracker):
    tracker.info("Writing pipeline_meta...")
    upsert_pipeline_meta(conn, "tag_version_count", version_name, core_hash)
    tracker.info("pipeline_meta updated for tag_version_count")
