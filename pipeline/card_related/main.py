import psycopg2
from psycopg2.extras import execute_values

from src.infra.dbf import dbf
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry


def main():
    logger = setup_logger("card_related")
    tracker = ErrorTracker(logger)

    conn = _step_connect(tracker)
    version_id = _step_get_version(conn, tracker)
    _step_check_complete(conn, version_id, tracker)
    card_ids = _step_load_card_ids(conn, version_id, tracker)
    rows = _step_parse_related_cards(card_ids, tracker)
    _step_write(conn, version_id, rows, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection ──────────────────────────────────────────────────────

def _step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "card_related 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS card_related (
                version_id  INTEGER NOT NULL,
                src_dbf_id  INTEGER NOT NULL,
                tgt_dbf_id  INTEGER NOT NULL,
                PRIMARY KEY (version_id, src_dbf_id, tgt_dbf_id),
                FOREIGN KEY (version_id, src_dbf_id) REFERENCES card_raw(version_id, dbf_id)
            )
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_card_related_rev
            ON card_related (version_id, tgt_dbf_id)
        """)
    conn.commit()
    return conn


# ── Step 2: version lookup ─────────────────────────────────────────────────────

def _step_get_version(conn, tracker):
    tracker.info("Looking up latest version...")
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        if row is None:
            tracker.fatal(
                "No version row found — run version pipeline first",
                "card_related 失败",
                "version 表为空，请先运行 version 管道",
            )
        version_id = row[0]
        tracker.info(f"version_id = {version_id}")
        return version_id


# ── Step 3: integrity check ────────────────────────────────────────────────────

def _step_check_complete(conn, version_id, tracker):
    tracker.info("Checking if already imported...")
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM card_related WHERE version_id = %s", (version_id,))
        count = cur.fetchone()[0]
        if count > 0:
            tracker.info(f"Already complete — {count} rows exist for version_id={version_id}")
            conn.close()
            tracker.summary_and_exit()


# ── Step 4: load valid dbf_ids ─────────────────────────────────────────────────

def _step_load_card_ids(conn, version_id, tracker):
    tracker.info("Loading valid dbf_ids from card_raw...")
    with conn.cursor() as cur:
        cur.execute("SELECT dbf_id FROM card_raw WHERE version_id = %s", (version_id,))
        rows = cur.fetchall()
        if not rows:
            tracker.fatal(
                "No card_raw data for this version — run card_raw pipeline first",
                "card_related 失败",
                "card_raw 无同版本数据，请先运行 card_raw 管道",
            )
        card_ids = {r[0] for r in rows}
        tracker.info(f"Loaded {len(card_ids)} valid dbf_ids")
        return card_ids


# ── Step 5: parse RELATED_CARDS ────────────────────────────────────────────────

def _step_parse_related_cards(card_ids, tracker):
    tracker.info("Reading RELATED_CARDS records...")
    records = dbf.read_records("RELATED_CARDS")
    if dbf.is_error(records):
        tracker.fatal(
            f"RELATED_CARDS: {dbf.error_message(records)}",
            "card_related 失败",
            f"RELATED_CARDS asset 读取失败: {dbf.error_message(records)}",
        )

    tracker.info(f"Parsing {len(records)} records...")
    seen = set()
    rows = []
    orphans = 0

    for rec in records:
        src_id = rec["m_cardId"]
        if src_id not in card_ids:
            orphans += 1
            tracker.error(f"RELATED_CARDS orphan: m_cardId={src_id} not in card_raw")
            continue
        tgt_id = rec["m_relatedCardDatabaseId"]
        key = (src_id, tgt_id)
        if key in seen:
            continue
        seen.add(key)
        rows.append((src_id, tgt_id))

    if orphans > 0:
        tracker.info(f"Orphans filtered: {orphans}")
    tracker.info(f"Parsed {len(rows)} valid related card rows")
    return rows


# ── Step 6: write ──────────────────────────────────────────────────────────────

def _step_write(conn, version_id, rows, tracker):
    tracker.info(f"Writing {len(rows)} rows...")

    tagged = [(version_id, src_id, tgt_id) for src_id, tgt_id in rows]

    try:
        with conn.cursor() as cur:
            execute_values(cur,
                "INSERT INTO card_related (version_id, src_dbf_id, tgt_dbf_id) VALUES %s",
                tagged,
                page_size=1000,
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    tracker.info(f"Wrote {len(tagged)} rows")
