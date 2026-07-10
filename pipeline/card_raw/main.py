import psycopg2
from psycopg2.extras import execute_values

from src.infra.dbf import dbf
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry

from ._clean import LOCALES, _clean_card, _step_parse_set_timing


def main():
    logger = setup_logger("card_raw")
    tracker = ErrorTracker(logger)

    conn = _step_connect(tracker)
    version_id = _step_get_version(conn, tracker)
    _step_check_complete(conn, version_id, tracker)

    event_map = _step_load_event_map(tracker)
    cards = _step_parse_cards(event_map, tracker)
    set_map = _step_parse_set_timing(set(c["m_ID"] for c in cards), event_map, tracker)
    _step_write(conn, version_id, cards, set_map, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection ──────────────────────────────────────────────────────

def _step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "card_raw 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS card_raw (
                version_id   INTEGER NOT NULL REFERENCES version(id),
                dbf_id       INTEGER NOT NULL,
                set_id       INTEGER,
                guid         TEXT,
                artist_name  TEXT,
                data         JSONB NOT NULL,
                PRIMARY KEY (version_id, dbf_id)
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS card_locale (
                version_id   INTEGER NOT NULL,
                dbf_id       INTEGER NOT NULL,
                locale       TEXT NOT NULL,
                name         TEXT NOT NULL DEFAULT '',
                short_name   TEXT NOT NULL DEFAULT '',
                flavor_text  TEXT NOT NULL DEFAULT '',
                how_to_get   TEXT NOT NULL DEFAULT '',
                PRIMARY KEY (version_id, dbf_id, locale),
                FOREIGN KEY (version_id, dbf_id) REFERENCES card_raw(version_id, dbf_id)
            )
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_card_locale_v_loc_name
            ON card_locale (version_id, locale, name)
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_card_locale_name_trgm
            ON card_locale USING gin (name gin_trgm_ops)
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
                "card_raw 失败",
                "version 表为空，请先运行 version 管道",
            )
        version_id = row[0]
        tracker.info(f"version_id = {version_id}")
        return version_id


# ── Step 3: integrity check ────────────────────────────────────────────────────

def _step_check_complete(conn, version_id, tracker):
    tracker.info("Checking if already imported...")
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM card_raw WHERE version_id = %s", (version_id,))
        count = cur.fetchone()[0]
        if count > 0:
            tracker.info(f"Already complete — {count} rows exist for version_id={version_id}")
            conn.close()
            tracker.summary_and_exit()


# ── Step 4: EventMap ───────────────────────────────────────────────────────────

def _step_load_event_map(tracker):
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

def _step_parse_cards(event_map, tracker):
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
        cleaned = _clean_card(rec, event_map, tracker)
        cards.append(cleaned)
    tracker.info(f"Parsed {len(cards)} cards")
    return cards


# ── Step 7: assemble & write ───────────────────────────────────────────────────

def _step_write(conn, version_id, cards, set_map, tracker):
    tracker.info("Assembling rows...")

    card_raw_rows = []
    card_locale_rows = []

    for c in cards:
        dbf_id = c["m_ID"]
        set_id = set_map.get(dbf_id)
        guid = _extract_guid(c)
        artist_name = c.get("m_artistName") or None

        card_raw_rows.append((version_id, dbf_id, set_id, guid, artist_name, _to_jsonb(c)))

        for loc in LOCALES:
            card_locale_rows.append((
                version_id, dbf_id, loc,
                _locale_text(c, "m_name", loc),
                _locale_text(c, "m_shortName", loc),
                _locale_text(c, "m_flavorText", loc),
                _locale_text(c, "m_howToGetCard", loc),
            ))

    tracker.info(f"Writing {len(card_raw_rows)} card_raw + {len(card_locale_rows)} card_locale rows...")

    try:
        with conn.cursor() as cur:
            execute_values(cur,
                "INSERT INTO card_raw (version_id, dbf_id, set_id, guid, artist_name, data) VALUES %s",
                card_raw_rows,
                page_size=1000,
            )
            execute_values(cur,
                "INSERT INTO card_locale (version_id, dbf_id, locale, name, "
                "short_name, flavor_text, how_to_get) VALUES %s",
                card_locale_rows,
                page_size=1000,
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    tracker.info(f"Wrote {len(card_raw_rows)} card_raw + {len(card_locale_rows)} card_locale rows")


def _extract_guid(card):
    val = card.get("m_noteMiniGuid")
    if val is None or val == "":
        return None
    return val


def _locale_text(card, field, locale):
    val = card.get(field, {})
    if isinstance(val, dict):
        return val.get(locale) or ""
    return ""


def _to_jsonb(card):
    import json
    return json.dumps(card, ensure_ascii=False)
