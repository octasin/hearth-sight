"""card_race pipeline — import CARD_RACE into PG card_race table.

Pure mapping table: race_id → tag_id + sort_order.
Race names are resolved via tag_enum WHERE enum_class='TAG_RACE' AND variant='s_raceNames'.
"""

import re
from pathlib import Path

import psycopg2

from src.infra.dbf import dbf
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry

DDL_CARD_RACE = """
    DROP TABLE IF EXISTS card_race;
    CREATE TABLE card_race (
        race_id    INTEGER PRIMARY KEY,
        tag_id     INTEGER NOT NULL,
        sort_order INTEGER NOT NULL DEFAULT -1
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


FULL_CS = Path("artifacts/full_cs")


def run():
    logger = setup_logger("card_race")
    tracker = ErrorTracker(logger)
    tracker.info("card_race pipeline started")

    conn = step_connect(tracker)
    version_name, core_hash = step_get_version(conn, tracker)
    if step_check_version(conn, version_name, core_hash, tracker):
        conn.close()
        tracker.info("card_race is up to date — skipping")
        return
    records = step_load_dbf(tracker)
    sort_order_map = step_extract_sort_order(tracker)
    step_write(conn, records, sort_order_map, tracker)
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


# ── Step 2b: version check ────────────────────────────────────────────────────

def step_check_version(conn, version_name, core_hash, tracker):
    """Check if card_race is already up to date. Returns True to skip."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT version_name, core_hash FROM pipeline_meta WHERE table_name = 'card_race'"
        )
        row = cur.fetchone()

    if row is None:
        tracker.info("card_race: first run, no pipeline_meta record")
        return False

    meta_version, meta_hash = row
    if meta_version == version_name and meta_hash == core_hash:
        tracker.info(f"card_race already up to date ({version_name} / {core_hash})")
        return True

    tracker.info(f"card_race outdated — meta: {meta_version} / {meta_hash}, "
                 f"current: {version_name} / {core_hash}")
    return False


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


# ── Step 3: extract race sort order from full_cs ─────────────────────────────

def step_extract_sort_order(tracker):
    """Extract dual-race render order from EntityBase.SortRaceList().

    Returns {race_id: sort_order} dict. Empty dict if extraction fails.
    """
    tracker.info("Extracting race sort order from EntityBase.cs...")
    entity_base = FULL_CS / "EntityBase.cs"
    if not entity_base.exists():
        tracker.error(f"{entity_base} not found — run full_cs pipeline first. "
                      f"All races will have sort_order = -1")
        return {}

    text = entity_base.read_text(encoding="utf-8")

    # Match: TAG_RACE[] order = new TAG_RACE[N] { TAG_RACE.XXX, ... };
    pattern = r'TAG_RACE\[\]\s*\w+\s*=\s*new\s+TAG_RACE\[\d+\]\s*\{(.+?)\};'
    matches = list(re.finditer(pattern, text, re.DOTALL))
    if not matches:
        tracker.error("Could not find SortRaceList order array in EntityBase.cs — "
                      f"format may have changed. All races will have sort_order = -1")
        return {}
    if len(matches) > 1:
        tracker.error(f"Found {len(matches)} order array candidates in EntityBase.cs — "
                      f"expected exactly 1. All races will have sort_order = -1")
        return {}

    names = re.findall(r'TAG_RACE\.(\w+)', matches[0].group(1))
    if not names:
        tracker.error("SortRaceList order array found but empty — "
                      f"all races will have sort_order = -1")
        return {}

    # Parse TAG_RACE.cs to map enum name → race_id
    tag_race_cs = FULL_CS / "TAG_RACE.cs"
    if not tag_race_cs.exists():
        tracker.error(f"{tag_race_cs} not found — cannot map enum names to race_id")
        return {}

    enum_text = tag_race_cs.read_text(encoding="utf-8")
    name_to_id = {}
    for em in re.finditer(r'(\w+)\s*=\s*(\d+)', enum_text):
        name_to_id[em.group(1)] = int(em.group(2))

    sort_order_map = {}
    for idx, name in enumerate(names):
        rid = name_to_id.get(name)
        if rid is None:
            tracker.warn(f"TAG_RACE.{name} from SortRaceList not found in TAG_RACE.cs enum")
        else:
            sort_order_map[rid] = idx

    tracker.info(f"Extracted sort order for {len(sort_order_map)} races "
                 f"({len(names) - len(sort_order_map)} enum names missing)")
    return sort_order_map


# ── Step 4: TRUNCATE + INSERT ────────────────────────────────────────────────

def step_write(conn, records, sort_order_map, tracker):
    tracker.info("Writing card_race table...")

    value_lines = []
    for rec in records:
        race_id = rec["m_ID"]
        tag_id = rec["m_isRaceTagId"]
        sort_order = sort_order_map.get(race_id, -1)
        value_lines.append(f"({race_id},{tag_id},{sort_order})")

    try:
        with conn.cursor() as cur:
            cur.execute(DDL_CARD_RACE)
            if value_lines:
                sql = ("INSERT INTO card_race (race_id, tag_id, sort_order) VALUES "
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


# ── Step 5: write pipeline_meta ──────────────────────────────────────────────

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
