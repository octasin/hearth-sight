import psycopg2
from psycopg2.extras import execute_values

from src.infra.dbf import dbf
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry

from ._clean import LOCALES, build_locale_text, clean_card, step_parse_set_timing


def run():
    logger = setup_logger("card_raw")
    tracker = ErrorTracker(logger)

    conn = step_connect(tracker)
    version_id = step_get_version(conn, tracker)
    step_check_complete(conn, version_id, tracker)

    event_map = step_load_event_map(tracker)
    cards = step_parse_cards(event_map, tracker)
    set_map = step_parse_set_timing(set(c["m_ID"] for c in cards), event_map, tracker)
    step_write(conn, version_id, cards, set_map, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection ──────────────────────────────────────────────────────

def step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "card_raw 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute("""
            DO $$ BEGIN
                CREATE TYPE locale_text AS (
                    "enUS" TEXT, "deDE" TEXT, "esES" TEXT, "esMX" TEXT,
                    "frFR" TEXT, "itIT" TEXT, "jaJP" TEXT, "koKR" TEXT,
                    "plPL" TEXT, "ptBR" TEXT, "ruRU" TEXT, "thTH" TEXT,
                    "zhCN" TEXT, "zhTW" TEXT
                );
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$;
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS card_raw (
                version_id   INTEGER NOT NULL REFERENCES version(id),
                dbf_id       INTEGER NOT NULL,
                set_id       INTEGER,
                guid         TEXT,
                artist_name  TEXT,
                name         locale_text NOT NULL,
                short_name   locale_text NOT NULL,
                flavor_text  locale_text NOT NULL,
                how_to_get   locale_text NOT NULL,
                data         JSONB NOT NULL,
                PRIMARY KEY (version_id, dbf_id)
            )
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_card_raw_name_zhcn_trgm
            ON card_raw USING gin (((name).\"zhCN\") gin_trgm_ops)
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_card_raw_name_enus_trgm
            ON card_raw USING gin (((name).\"enUS\") gin_trgm_ops)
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
                "card_raw 失败",
                "version 表为空，请先运行 version 管道",
            )
        version_id = row[0]
        tracker.info(f"version_id = {version_id}")
        return version_id


# ── Step 3: integrity check ────────────────────────────────────────────────────

def step_check_complete(conn, version_id, tracker):
    tracker.info("Checking if already imported...")
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM card_raw WHERE version_id = %s", (version_id,))
        count = cur.fetchone()[0]
        if count > 0:
            tracker.info(f"Already complete — {count} rows exist for version_id={version_id}")
            conn.close()
            tracker.summary_and_exit()


# ── Step 4: EventMap ───────────────────────────────────────────────────────────

def step_load_event_map(tracker):
    tracker.info("Loading EventMap...")
    event_map = dbf.read_event_map()
    if dbf.is_error(event_map):
        tracker.fatal(
            f"EventMap: {dbf.error_message(event_map)}",
            "card_raw 失败",
            f"EventMap 加载失败: {dbf.error_message(event_map)}",
        )
    tracker.info(f"EventMap loaded — {len(event_map)} entries")
    return event_map


# ── Step 5: CARD parsing ───────────────────────────────────────────────────────

def step_parse_cards(event_map, tracker):
    tracker.info("Reading CARD records...")
    records = dbf.read_records("CARD")
    if dbf.is_error(records):
        tracker.fatal(
            f"CARD: {dbf.error_message(records)}",
            "card_raw 失败",
            f"CARD asset 读取失败: {dbf.error_message(records)}",
        )

    tracker.info(f"Parsing {len(records)} CARD records...")
    cards = []
    for rec in records:
        cleaned = clean_card(rec, event_map, tracker)
        cards.append(cleaned)
    tracker.info(f"Parsed {len(cards)} cards")
    return cards


# ── Step 7: assemble & write ───────────────────────────────────────────────────

def step_write(conn, version_id, cards, set_map, tracker):
    tracker.info("Assembling rows...")

    import json as _json

    value_lines = []
    for c in cards:
        dbf_id = c["m_ID"]
        set_id = set_map.get(dbf_id)
        set_str = str(set_id) if set_id is not None else "NULL"
        guid = extract_guid(c)
        artist = c.get("m_artistName") or None

        guid_str = "NULL" if guid is None else "'" + guid.replace("'", "''") + "'"
        artist_str = "NULL" if artist is None else "'" + artist.replace("'", "''") + "'"

        name_lt = build_locale_text(lambda loc, c=c: (c.get("m_name", {}) or {}).get(loc, ""))
        short_lt = build_locale_text(lambda loc, c=c: (c.get("m_shortName", {}) or {}).get(loc, ""))
        flavor_lt = build_locale_text(lambda loc, c=c: (c.get("m_flavorText", {}) or {}).get(loc, ""))
        howto_lt = build_locale_text(lambda loc, c=c: (c.get("m_howToGetCard", {}) or {}).get(loc, ""))

        data_json = _json.dumps(c, ensure_ascii=False)
        data_str = "'" + data_json.replace("'", "''") + "'"

        value_lines.append(
            f"({version_id},{dbf_id},{set_str},{guid_str},{artist_str},"
            f"{name_lt},{short_lt},{flavor_lt},{howto_lt},{data_str})"
        )

    tracker.info(f"Writing {len(value_lines)} card_raw rows...")

    try:
        with conn.cursor() as cur:
            if value_lines:
                sql = (
                    "INSERT INTO card_raw (version_id, dbf_id, set_id, guid, artist_name, "
                    "name, short_name, flavor_text, how_to_get, data) VALUES "
                    + ",".join(value_lines)
                )
                cur.execute(sql)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    tracker.info(f"Wrote {len(value_lines)} card_raw rows")


def extract_guid(card):
    val = card.get("m_noteMiniGuid")
    if val is None or val == "":
        return None
    return val


def locale_text(card, field, locale):
    val = card.get(field, {})
    if isinstance(val, dict):
        return val.get(locale) or ""
    return ""


def to_jsonb(card):
    import json
    return json.dumps(card, ensure_ascii=False)
