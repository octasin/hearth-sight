import psycopg2
from psycopg2.extras import execute_values

from src.infra.dbf import dbf
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry


def _compute_tag_values(origin_value, is_power_keyword, is_reference):
    """Translate C# EntityDef.LoadTagFromDBF_SetTags logic to value/ref_value.

    | is_reference | is_power_keyword | value          | ref_value      |
    | FALSE        | —                | origin_value   | NULL           |
    | TRUE         | TRUE             | origin_value   | origin_value   |
    | TRUE         | FALSE            | 0              | origin_value   |
    """
    if is_reference:
        if is_power_keyword:
            return origin_value, origin_value
        else:
            return 0, origin_value
    else:
        return origin_value, None


def run():
    logger = setup_logger("card_tag")
    tracker = ErrorTracker(logger)

    conn = step_connect(tracker)
    version_id = step_get_version(conn, tracker)
    step_check_complete(conn, version_id, tracker)
    card_ids = step_load_card_ids(conn, version_id, tracker)
    rows = step_parse_tags(card_ids, tracker)
    step_write(conn, version_id, rows, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection ──────────────────────────────────────────────────────

def step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "card_tag 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS card_tag (
                version_id       INTEGER NOT NULL,
                dbf_id           INTEGER NOT NULL,
                tag_id           INTEGER NOT NULL,
                origin_value     INTEGER NOT NULL,
                is_power_keyword BOOLEAN NOT NULL DEFAULT FALSE,
                is_reference     BOOLEAN NOT NULL DEFAULT FALSE,
                value            INTEGER NOT NULL,
                ref_value        INTEGER,
                PRIMARY KEY (version_id, dbf_id, tag_id),
                FOREIGN KEY (version_id, dbf_id) REFERENCES card_asset_data(version_id, m_id)
            ) PARTITION BY LIST (version_id)
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_card_tag_v_t
            ON card_tag (version_id, tag_id)
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_card_tag_v_t_v
            ON card_tag (version_id, tag_id, value)
        """)
    conn.commit()
    return conn


# ── Step 2: version lookup ─────────────────────────────────────────────────────

def step_get_version(conn, tracker):
    tracker.info("Looking up latest version...")
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        if row is None:
            tracker.fatal(
                "No version row found — run version pipeline first",
                "card_tag 失败",
                "version 表为空，请先运行 version 管道",
            )
        version_id = row[0]
        tracker.info(f"version_id = {version_id}")
        return version_id


# ── Step 3: integrity check ────────────────────────────────────────────────────

def step_check_complete(conn, version_id, tracker):
    tracker.info("Checking if already imported...")
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM card_tag WHERE version_id = %s", (version_id,))
        count = cur.fetchone()[0]
        if count > 0:
            tracker.info(f"Already complete — {count} rows exist for version_id={version_id}")
            conn.close()
            tracker.summary_and_exit()


# ── Step 4: load valid dbf_ids ─────────────────────────────────────────────────

def step_load_card_ids(conn, version_id, tracker):
    tracker.info("Loading valid dbf_ids from card_asset_data...")
    with conn.cursor() as cur:
        cur.execute("SELECT m_id FROM card_asset_data WHERE version_id = %s", (version_id,))
        rows = cur.fetchall()
        if not rows:
            tracker.fatal(
                "No card_asset_data for this version — run card_asset_data pipeline first",
                "card_tag 失败",
                "card_asset_data 无同版本数据，请先运行 card_asset_data 管道",
            )
        card_ids = {r[0] for r in rows}
        tracker.info(f"Loaded {len(card_ids)} valid dbf_ids")
        return card_ids


# ── Step 5: parse CARD_TAG ─────────────────────────────────────────────────────

def step_parse_tags(card_ids, tracker):
    tracker.info("Reading CARD_TAG records...")
    records = dbf.read_records("CARD_TAG")
    if dbf.is_error(records):
        tracker.fatal(
            f"CARD_TAG: {dbf.error_message(records)}",
            "card_tag 失败",
            f"CARD_TAG asset 读取失败: {dbf.error_message(records)}",
        )

    tracker.info(f"Parsing {len(records)} records...")
    rows = []
    orphans = 0
    for rec in records:
        cid = rec["m_cardId"]
        if cid not in card_ids:
            orphans += 1
            tracker.error(f"CARD_TAG orphan: m_cardId={cid} not in card_asset_data")
            continue
        origin = rec["m_tagValue"]
        is_pk = bool(rec.get("m_isPowerKeywordTag", False))
        is_ref = bool(rec.get("m_isReferenceTag", False))
        value, ref_value = _compute_tag_values(origin, is_pk, is_ref)
        rows.append((cid, rec["m_tagId"], origin, is_pk, is_ref, value, ref_value))

    if orphans > 0:
        tracker.info(f"Orphans filtered: {orphans}")
    tracker.info(f"Parsed {len(rows)} valid tag rows")
    return rows


# ── Step 6: write ──────────────────────────────────────────────────────────────

def step_write(conn, version_id, rows, tracker):
    tracker.info(f"Writing {len(rows)} rows...")

    tagged = [(version_id, dbf_id, tag_id, origin, is_pk, is_ref, value, ref_value)
              for dbf_id, tag_id, origin, is_pk, is_ref, value, ref_value in rows]

    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE TABLE IF NOT EXISTS card_tag_v{version_id} "
                f"PARTITION OF card_tag FOR VALUES IN ({version_id})"
            )
            execute_values(cur,
                "INSERT INTO card_tag (version_id, dbf_id, tag_id, origin_value, "
                "is_power_keyword, is_reference, value, ref_value) VALUES %s",
                tagged,
                page_size=1000,
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    tracker.info(f"Wrote {len(tagged)} rows")
