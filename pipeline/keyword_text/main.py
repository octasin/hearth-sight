"""keyword_text pipeline — import KEYWORD_TEXT into PG keyword_text table."""

import psycopg2

from src.infra.dbf import dbf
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

DDL_KEYWORD_TEXT = """
    CREATE TABLE IF NOT EXISTS keyword_text (
        tag_id     INTEGER PRIMARY KEY,
        name       locale_text NOT NULL,
        text       locale_text NOT NULL,
        ref_text   locale_text NOT NULL,
        note       TEXT NOT NULL DEFAULT '',
        sort_order INTEGER NOT NULL DEFAULT 0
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



def run():
    logger = setup_logger("keyword_text")
    tracker = ErrorTracker(logger)
    tracker.info("keyword_text pipeline started")

    conn = step_connect(tracker)
    version_name, core_hash = step_get_version(conn, tracker)
    if step_check_version(conn, version_name, core_hash, tracker):
        conn.close()
        tracker.info("keyword_text is up to date — skipping")
        return
    records = step_load_dbf(tracker)
    global_txts = step_load_global_txts(tracker)
    step_write(conn, records, global_txts, tracker)
    step_write_meta(conn, version_name, core_hash, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection + DDL ──────────────────────────────────────────────

def step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "keyword_text 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute(DDL_LOCALE_TEXT_TYPE)
        cur.execute(DDL_KEYWORD_TEXT)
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
                      "keyword_text 失败", "version 表为空，请先运行 version 管道")

    version_name, core_hash = row
    tracker.info(f"Version: {version_name} ({core_hash})")
    return version_name, core_hash


# ── Step 2b: version check ────────────────────────────────────────────────────

def step_check_version(conn, version_name, core_hash, tracker):
    """Check if keyword_text is already up to date. Returns True to skip."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT version_name, core_hash FROM pipeline_meta WHERE table_name = 'keyword_text'"
        )
        row = cur.fetchone()

    if row is None:
        tracker.info("keyword_text: first run, no pipeline_meta record")
        return False

    meta_version, meta_hash = row
    if meta_version == version_name and meta_hash == core_hash:
        tracker.info(f"keyword_text already up to date ({version_name} / {core_hash})")
        return True

    tracker.info(f"keyword_text outdated — meta: {meta_version} / {meta_hash}, "
                 f"current: {version_name} / {core_hash}")
    return False


# ── Step 3: read KEYWORD_TEXT dbf ────────────────────────────────────────────

def step_load_dbf(tracker):
    tracker.info("Reading KEYWORD_TEXT dbf asset...")
    records = dbf.read_records("KEYWORD_TEXT")
    if dbf.is_error(records):
        tracker.fatal(f"KEYWORD_TEXT: {dbf.error_message(records)}",
                      "keyword_text 失败", f"KEYWORD_TEXT 读取失败: {dbf.error_message(records)}")
    tracker.info(f"KEYWORD_TEXT: {len(records)} records")
    return records


# ── Step 4: load 14 locale GLOBAL.txt ────────────────────────────────────────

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


# ── Step 5: TRUNCATE + INSERT ────────────────────────────────────────────────

def step_write(conn, records, global_txts, tracker):
    tracker.info("Writing keyword_text table...")

    missed = {"name": {}, "text": {}, "ref_text": {}}

    value_lines = []
    for rec in records:
        tag_id = rec["m_tagId"]
        m_name = rec.get("m_name", "")
        m_text = rec.get("m_text", "")
        m_ref_text = rec.get("m_refText", "")

        name_lt = _build_lt_silent(global_txts, m_name, missed["name"])
        text_lt = _build_lt_silent(global_txts, m_text, missed["text"])
        ref_text_lt = _build_lt_silent(global_txts, m_ref_text, missed["ref_text"])

        note = rec.get("m_noteDesc", "")
        sort_order = rec.get("m_tooltipInitOrder", 0)

        value_lines.append(
            f"({tag_id},{name_lt},{text_lt},{ref_text_lt},"
            f"{_pg_escape(note)},{sort_order})"
        )

    for field in ["name", "text", "ref_text"]:
        entries = missed[field]
        if not entries:
            continue
        tracker.warn(f"{len(entries)} GLOBAL_KEYs not found for '{field}'")
        for global_key, locales in sorted(entries.items()):
            if len(locales) == 14:
                tracker.warn(f"  {global_key}: all 14 locales")
            else:
                tracker.warn(f"  {global_key}: missing in {', '.join(sorted(locales))}")

    try:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE keyword_text")
            if value_lines:
                sql = ("INSERT INTO keyword_text (tag_id, name, text, ref_text, note, sort_order) VALUES "
                       + ",".join(value_lines))
                cur.execute(sql)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    # Verify
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM keyword_text")
        count = cur.fetchone()[0]

    if count == 0:
        tracker.fatal("keyword_text table is empty after write — KEYWORD_TEXT should not be empty",
                      "keyword_text 失败", "keyword_text 写入后为空，KEYWORD_TEXT 不应为空")

    tracker.info(f"Written {count} rows to keyword_text")


def _build_lt_silent(global_txts, global_key, missed):
    """Build a locale_text SQL expression with GLOBAL_KEY fallback.

    missed: {global_key: set(missing_locales)} dict, mutated in place.
    If global_key is empty, returns empty string (source data has no value).
    """
    def getter(loc):
        if not global_key:
            return ""
        val = global_txts[loc].get(global_key)
        if val is not None:
            return val
        missed.setdefault(global_key, set()).add(loc)
        return global_key

    return build_locale_text(getter)


# ── Step 6: write pipeline_meta ──────────────────────────────────────────────

def step_write_meta(conn, version_name, core_hash, tracker):
    tracker.info("Writing pipeline_meta...")
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at) "
            "VALUES ('keyword_text', %s, %s, now()) "
            "ON CONFLICT (table_name) DO UPDATE SET "
            "    version_name = EXCLUDED.version_name, "
            "    core_hash = EXCLUDED.core_hash, "
            "    refreshed_at = now()",
            (version_name, core_hash),
        )
    conn.commit()
    tracker.info("pipeline_meta updated for keyword_text")
