"""set_registry pipeline — extract set metadata from CARD_SET dbf, write to PG.

Incremental via pipeline_meta. Auto fields overwritten on UPDATE;
is_wild / is_standard are editor-managed, pipeline never touches them.
"""

import psycopg2

from src.infra.dbf import dbf
from src.infra.enum_extractor import enum_extractor
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import (
    get_pg_connection_with_retry,
    ensure_pipeline_meta,
    pipeline_meta_is_fresh,
    upsert_pipeline_meta,
)

DDL = """
    CREATE TABLE IF NOT EXISTS set_registry (
        set_id              INTEGER PRIMARY KEY,
        is_wild             BOOLEAN NOT NULL DEFAULT false,
        is_standard         BOOLEAN NOT NULL DEFAULT false,
        enum_name           TEXT,
        release_order       INTEGER,
        is_collectible      BOOLEAN,
        is_expansion        BOOLEAN,
        craftable_when_wild BOOLEAN,
        set_filter_event    TEXT,
        standard_event      TEXT
    )
"""


def run():
    logger = setup_logger("set_registry")
    tracker = ErrorTracker(logger)
    tracker.info("set_registry pipeline started")

    conn = step_connect(tracker)
    version_name, core_hash = step_get_version(conn, tracker)
    if step_check_version(conn, version_name, core_hash, tracker):
        conn.close()
        tracker.info("set_registry is up to date — skipping")
        return

    card_set_records = step_card_set(tracker)
    event_map = step_event_map(tracker)
    tag_card_set = step_tag_card_set(tracker)
    rows = step_build(card_set_records, event_map, tag_card_set, tracker)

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
        tracker.fatal(f"PG connection failed: {e}", "set_registry 失败", f"PG 连接失败: {e}")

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
                      "set_registry 失败", "version 表为空，请先运行 version 管道")

    version_name, core_hash = row
    tracker.info(f"Version: {version_name} ({core_hash})")
    return version_name, core_hash


# ── Step 2b: version check ────────────────────────────────────────────────────

def step_check_version(conn, version_name, core_hash, tracker):
    if pipeline_meta_is_fresh(conn, "set_registry", version_name, core_hash):
        tracker.info(f"set_registry already up to date ({version_name} / {core_hash})")
        return True
    tracker.info(f"set_registry: will refresh ({version_name} / {core_hash})")
    return False


# ── Step 3: CARD_SET dbf ─────────────────────────────────────────────────────

def step_card_set(tracker):
    tracker.info("Extracting CARD_SET...")
    records = dbf.read_records("CARD_SET")
    if dbf.is_error(records):
        tracker.fatal(f"CARD_SET: {dbf.error_message(records)}",
                      "set_registry 失败", f"CARD_SET asset 读取失败: {dbf.error_message(records)}")
    tracker.info(f"CARD_SET: {len(records)} records")
    return records


# ── Step 4: EventMap ─────────────────────────────────────────────────────────

def step_event_map(tracker):
    tracker.info("Extracting EventMap...")
    event_map = dbf.read_event_map()
    if dbf.is_error(event_map):
        tracker.error(f"EventMap: {dbf.error_message(event_map)} — standard_event will be empty")
        return {}
    tracker.info(f"EventMap: {len(event_map)} entries")
    return event_map


# ── Step 5: TAG_CARD_SET enum ────────────────────────────────────────────────

def step_tag_card_set(tracker):
    tracker.info("Extracting TAG_CARD_SET enum...")
    result = enum_extractor.extract("TAG_CARD_SET")
    if enum_extractor.is_error(result):
        tracker.fatal(f"TAG_CARD_SET extraction failed: {enum_extractor.error_message(result)}",
                      "set_registry 失败", f"TAG_CARD_SET 枚举提取失败: {enum_extractor.error_message(result)}")
    tracker.info(f"TAG_CARD_SET: {len(result)} entries")
    return result


# ── Step 6: build rows ───────────────────────────────────────────────────────

def step_build(card_set_records, event_map, tag_card_set, tracker):
    tracker.info("Building set rows...")
    rows = []
    for rec in sorted(card_set_records, key=lambda r: r.get("m_ID", 0) or 0):
        sid = rec.get("m_ID")
        if sid is None:
            continue

        enum_name = tag_card_set.get(sid)

        set_filter_event_id = rec.get("m_setFilterEvent", 0)
        standard_event_id = rec.get("m_standardEvent", 0)

        rows.append((
            sid,
            enum_name,
            rec.get("m_releaseOrder", 0),
            rec.get("m_isCollectible", 0) == 1,
            rec.get("m_isExpansionCardSet", 0) == 1,
            rec.get("m_craftableWhenWild", 0) == 1,
            event_map.get(set_filter_event_id, ""),
            event_map.get(standard_event_id, ""),
        ))

    tracker.info(f"Built {len(rows)} rows")
    return rows


# ── Step 7: write PG ─────────────────────────────────────────────────────────

_SET_SQL = """
    INSERT INTO set_registry
        (set_id, enum_name, release_order,
         is_collectible, is_expansion, craftable_when_wild,
         set_filter_event, standard_event)
    VALUES %s
    ON CONFLICT (set_id) DO UPDATE SET
        enum_name = EXCLUDED.enum_name,
        release_order = EXCLUDED.release_order,
        is_collectible = EXCLUDED.is_collectible,
        is_expansion = EXCLUDED.is_expansion,
        craftable_when_wild = EXCLUDED.craftable_when_wild,
        set_filter_event = EXCLUDED.set_filter_event,
        standard_event = EXCLUDED.standard_event
"""


def step_write(conn, rows, tracker):
    tracker.info(f"Writing {len(rows)} rows to set_registry...")
    try:
        with conn.cursor() as cur:
            from psycopg2.extras import execute_values
            execute_values(cur, _SET_SQL, rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM set_registry")
        tracker.info(f"set_registry now has {cur.fetchone()[0]} rows")


# ── Step 8: pipeline_meta ────────────────────────────────────────────────────

def step_write_meta(conn, version_name, core_hash, tracker):
    tracker.info("Writing pipeline_meta...")
    upsert_pipeline_meta(conn, "set_registry", version_name, core_hash)
    tracker.info("pipeline_meta updated for set_registry")
