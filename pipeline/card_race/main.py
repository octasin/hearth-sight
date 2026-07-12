"""card_race pipeline — import CARD_RACE into PG card_race table."""

import psycopg2

from src.infra.dbf import dbf
from src.infra.enum_extractor import enum_extractor
from src.infra.game_strings import game_strings
from src.infra.locale_text import LOCALES, build_locale_text, _pg_escape
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry
from src.infra.strings import strings

DDL_LOCALE_TEXT_TYPE = """
    DO $$ BEGIN
        CREATE TYPE locale_text AS (
            "enUS" TEXT, "deDE" TEXT, "esES" TEXT, "esMX" TEXT,
            "frFR" TEXT, "itIT" TEXT, "jaJP" TEXT, "koKR" TEXT,
            "plPL" TEXT, "ptBR" TEXT, "ruRU" TEXT, "thTH" TEXT,
            "zhCN" TEXT, "zhTW" TEXT
        );
    EXCEPTION WHEN duplicate_object THEN NULL;
    END $$;
"""

DDL_CARD_RACE = """
    CREATE TABLE IF NOT EXISTS card_race (
        race_id INTEGER PRIMARY KEY,
        tag_id  INTEGER NOT NULL,
        name    locale_text NOT NULL
    )
"""

DDL_PIPELINE_META = """
    CREATE TABLE IF NOT EXISTS pipeline_meta (
        table_name   TEXT PRIMARY KEY,
        version_name TEXT NOT NULL,
        core_hash    TEXT NOT NULL,
        refreshed_at TIMESTAMPTZ NOT NULL DEFAULT now()
    )
"""

MAX_WARN = 10


def run():
    logger = setup_logger("card_race")
    tracker = ErrorTracker(logger)
    tracker.info("card_race pipeline started")

    conn = step_connect(tracker)
    version_name, core_hash = step_get_version(conn, tracker)
    records = step_load_dbf(tracker)
    tag_race_enum = step_extract_enum(tracker)
    gs_map = step_load_game_strings(tracker)
    global_txts = step_load_global_txts(tracker)
    step_write(conn, records, tag_race_enum, gs_map, global_txts, tracker)
    step_write_meta(conn, version_name, core_hash, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection + DDL ──────────────────────────────────────────────

def step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "card_race 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute(DDL_LOCALE_TEXT_TYPE)
        cur.execute(DDL_CARD_RACE)
        cur.execute(DDL_PIPELINE_META)
    conn.commit()
    return conn


# ── Step 2: version lookup ───────────────────────────────────────────────────

def step_get_version(conn, tracker):
    tracker.info("Looking up latest version...")
    with conn.cursor() as cur:
        cur.execute("SELECT version_name, core_hash FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()

    if row is None:
        tracker.fatal("No version row — run version pipeline first",
                      "card_race 失败", "version 表为空，请先运行 version 管道")

    version_name, core_hash = row
    tracker.info(f"Version: {version_name} ({core_hash})")
    return version_name, core_hash


# ── Step 3: read CARD_RACE dbf ───────────────────────────────────────────────

def step_load_dbf(tracker):
    tracker.info("Reading CARD_RACE dbf asset...")
    records = dbf.read_records("CARD_RACE")
    if dbf.is_error(records):
        tracker.fatal(f"CARD_RACE: {dbf.error_message(records)}",
                      "card_race 失败", f"CARD_RACE 读取失败: {dbf.error_message(records)}")

    # Filter: skip entries where m_isRaceTagId = 0 (TAG_NOT_SET)
    filtered = [r for r in records if r.get("m_isRaceTagId", 0) != 0]
    tracker.info(f"CARD_RACE: {len(records)} records, {len(filtered)} race entries (excluded {len(records) - len(filtered)} with isRaceTagId=0)")
    return filtered


# ── Step 4: extract TAG_RACE enum ────────────────────────────────────────────

def step_extract_enum(tracker):
    tracker.info("Extracting TAG_RACE enum...")
    result = enum_extractor.extract("TAG_RACE")
    if enum_extractor.is_error(result):
        tracker.error(f"TAG_RACE enum extraction failed: {enum_extractor.error_message(result)} "
                      f"— race names will degrade to synthetic GLOBAL_KEY")
        return {}
    tracker.info(f"TAG_RACE: {len(result)} enum entries")
    return result


# ── Step 5: load s_raceNames game strings ────────────────────────────────────

def step_load_game_strings(tracker):
    tracker.info("Loading s_raceNames from GameStrings.cs...")
    result = game_strings.load_map("s_raceNames")
    if game_strings.is_error(result):
        tracker.error(f"s_raceNames map failed: {game_strings.error_message(result)} "
                      f"— GLOBAL_KEY will use GLOBAL_RACE_<ENUM_NAME> pattern")
        return {}
    tracker.info(f"s_raceNames: {len(result)} entries")
    return result


# ── Step 6: load 14 locale GLOBAL.txt ────────────────────────────────────────

def step_load_global_txts(tracker):
    tracker.info("Loading 14 locale GLOBAL.txt files...")
    global_txts = {}
    for loc in LOCALES:
        result = strings.load(loc, "GLOBAL")
        if strings.is_error(result):
            tracker.error(f"GLOBAL.txt not available for locale '{loc}': {strings.error_message(result)} "
                          f"— all translations for this locale will fall back to GLOBAL_KEY")
            global_txts[loc] = {}
        else:
            global_txts[loc] = result
    return global_txts


# ── Step 7: TRUNCATE + INSERT ────────────────────────────────────────────────

def step_write(conn, records, tag_race_enum, gs_map, global_txts, tracker):
    tracker.info("Writing card_race table...")

    missed = {}

    value_lines = []
    for rec in records:
        race_id = rec["m_ID"]
        tag_id = rec["m_isRaceTagId"]

        # Three-table join: race_id → enum_name → GLOBAL_KEY
        enum_name = tag_race_enum.get(race_id, "")
        if enum_name:
            global_key = gs_map.get(enum_name)
            if global_key is None:
                global_key = f"GLOBAL_RACE_{enum_name}"
        else:
            global_key = f"RACE_ID_{race_id}"

        name_lt = _build_lt_with_warn(global_txts, global_key, race_id, "name", missed, tracker)

        value_lines.append(f"({race_id},{tag_id},{name_lt})")

    # Summary
    for (loc, field), (warned, total) in sorted(missed.items()):
        if total > 0:
            tracker.info(f"GLOBAL_KEY miss summary [{field}]: {total} keys not found in {loc} "
                         f"(fallback to GLOBAL_KEY value)")

    try:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE card_race")
            if value_lines:
                sql = ("INSERT INTO card_race (race_id, tag_id, name) VALUES "
                       + ",".join(value_lines))
                cur.execute(sql)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    # Verify
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM card_race")
        count = cur.fetchone()[0]

    if count == 0:
        tracker.fatal("card_race table is empty after write — CARD_RACE should not be empty",
                      "card_race 失败", "card_race 写入后为空，CARD_RACE 不应为空")

    tracker.info(f"Written {count} rows to card_race")


def _build_lt_with_warn(global_txts, global_key, entity_id, field_name, missed, tracker):
    """Build a locale_text SQL expression with GLOBAL_KEY fallback and warning tracking.
    If global_key is empty, quietly returns empty string (source data has no value).
    """
    def getter(loc):
        if not global_key:
            return ""
        val = global_txts[loc].get(global_key)
        if val is not None:
            return val
        key = (loc, field_name)
        warned, total = missed.get(key, (0, 0))
        total += 1
        if warned < MAX_WARN:
            tracker.warn(f"{field_name} id={entity_id} '{global_key}': not in {loc} GLOBAL.txt — "
                         f"falling back to GLOBAL_KEY")
            warned += 1
        missed[key] = (warned, total)
        return global_key

    return build_locale_text(getter)


# ── Step 8: write pipeline_meta ──────────────────────────────────────────────

def step_write_meta(conn, version_name, core_hash, tracker):
    tracker.info("Writing pipeline_meta...")
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at) "
            "VALUES ('card_race', %s, %s, now()) "
            "ON CONFLICT (table_name) DO UPDATE SET "
            "    version_name = EXCLUDED.version_name, "
            "    core_hash = EXCLUDED.core_hash, "
            "    refreshed_at = now()",
            (version_name, core_hash),
        )
    conn.commit()
    tracker.info("pipeline_meta updated for card_race")
