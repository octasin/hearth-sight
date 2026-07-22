import psycopg2

from src.infra.dbf import dbf
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry, ensure_pipeline_meta, pipeline_meta_is_fresh, upsert_pipeline_meta

DDL_CARD_COUNTERPART = """
    CREATE TABLE IF NOT EXISTS card_counterpart (
        src_dbf_id  INTEGER NOT NULL,
        tgt_dbf_id  INTEGER NOT NULL,
        PRIMARY KEY (src_dbf_id, tgt_dbf_id)
    )
"""

DDL_IDX_COUNTERPART = """
    CREATE INDEX IF NOT EXISTS idx_card_counterpart_rev
    ON card_counterpart (tgt_dbf_id)
"""


def run():
    logger = setup_logger("card_counterpart")
    tracker = ErrorTracker(logger)

    conn = step_connect(tracker)
    version_id, version_name, core_hash = step_get_version(conn, tracker)
    if step_check_version(conn, version_name, core_hash, tracker):
        conn.close()
        tracker.info("card_counterpart is up to date — skipping")
        return
    card_ids = step_load_card_ids(conn, version_id, tracker)
    rows = step_parse_counterpart_cards(card_ids, tracker)
    step_write(conn, rows, tracker)
    step_write_meta(conn, version_name, core_hash, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection + DDL ──────────────────────────────────────────────

def step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "card_counterpart 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute(DDL_CARD_COUNTERPART)
        cur.execute(DDL_IDX_COUNTERPART)
    conn.commit()
    ensure_pipeline_meta(conn)
    return conn


# ── Step 2: version lookup ───────────────────────────────────────────────────

def step_get_version(conn, tracker):
    tracker.info("Looking up latest version...")
    with conn.cursor() as cur:
        cur.execute("SELECT id, version_name, core_hash FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        if row is None:
            tracker.fatal(
                "No version row found — run version pipeline first",
                "card_counterpart 失败",
                "version 表为空，请先运行 version 管道",
            )
        version_id, version_name, core_hash = row
        tracker.info(f"version_id = {version_id}, version_name = {version_name}")
        return version_id, version_name, core_hash


# ── Step 2b: version check ────────────────────────────────────────────────────

def step_check_version(conn, version_name, core_hash, tracker):
    """Check if card_counterpart is already up to date. Returns True to skip."""
    fresh = pipeline_meta_is_fresh(conn, "card_counterpart", version_name, core_hash)
    if fresh:
        tracker.info(f"card_counterpart already up to date ({version_name} / {core_hash})")
        return True
    tracker.info("card_counterpart outdated, will refresh")
    return False


# ── Step 3: load valid dbf_ids ───────────────────────────────────────────────

def step_load_card_ids(conn, version_id, tracker):
    tracker.info("Loading valid dbf_ids from card_asset_data...")
    with conn.cursor() as cur:
        cur.execute("SELECT m_id FROM card_asset_data WHERE version_id = %s", (version_id,))
        rows = cur.fetchall()
        if not rows:
            tracker.fatal(
                "No card_asset_data for this version — run card_asset_data pipeline first",
                "card_counterpart 失败",
                "card_asset_data 无同版本数据，请先运行 card_asset_data 管道",
            )
        card_ids = {r[0] for r in rows}
        tracker.info(f"Loaded {len(card_ids)} valid dbf_ids")
        return card_ids


# ── Step 4: parse COUNTERPART_CARDS ──────────────────────────────────────────

def step_parse_counterpart_cards(card_ids, tracker):
    tracker.info("Reading COUNTERPART_CARDS records...")
    records = dbf.read_records("COUNTERPART_CARDS")
    if dbf.is_error(records):
        tracker.fatal(
            f"COUNTERPART_CARDS: {dbf.error_message(records)}",
            "card_counterpart 失败",
            f"COUNTERPART_CARDS asset 读取失败: {dbf.error_message(records)}",
        )

    tracker.info(f"Parsing {len(records)} records...")
    seen = set()
    rows = []
    orphans = 0

    for rec in records:
        src_id = rec["m_primaryCardId"]
        if src_id not in card_ids:
            orphans += 1
            tracker.error(f"COUNTERPART_CARDS orphan: m_primaryCardId={src_id} not in card_asset_data")
            continue
        tgt_id = rec["m_deckEquivalentCardId"]
        key = (src_id, tgt_id)
        if key in seen:
            continue
        seen.add(key)
        rows.append((src_id, tgt_id))

    if orphans > 0:
        tracker.info(f"Orphans filtered: {orphans}")
    tracker.info(f"Parsed {len(rows)} valid counterpart card rows")
    return rows


# ── Step 5: TRUNCATE + INSERT ────────────────────────────────────────────────

def step_write(conn, rows, tracker):
    tracker.info(f"Writing {len(rows)} rows...")

    # Build value strings for raw INSERT (no composite types, but consistent with TRUNCATE pattern)
    value_lines = [f"({src},{tgt})" for src, tgt in rows]

    try:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE card_counterpart")
            if value_lines:
                sql = ("INSERT INTO card_counterpart (src_dbf_id, tgt_dbf_id) VALUES "
                       + ",".join(value_lines))
                cur.execute(sql)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    tracker.info(f"Wrote {len(value_lines)} rows to card_counterpart")


# ── Step 6: write pipeline_meta ─────────────────────────────────────────────

def step_write_meta(conn, version_name, core_hash, tracker):
    tracker.info("Writing pipeline_meta...")
    upsert_pipeline_meta(conn, "card_counterpart", version_name, core_hash)
    tracker.info("pipeline_meta updated for card_counterpart")
