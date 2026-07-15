"""tag_enum pipeline — discover enums from GameStrings.cs and populate PG tag_enum table.

TRUNCATE + INSERT each run. Version-tracked via pipeline_meta.
"""
import psycopg2

from src.infra.enum_extractor import enum_extractor
from src.infra.game_strings import game_strings
from src.infra.locale_text import LOCALES, build_locale_text
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry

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

DDL_TAG_ENUM = """
    CREATE TABLE IF NOT EXISTS tag_enum (
        enum_class  TEXT NOT NULL,
        variant     TEXT NOT NULL,
        value       INTEGER NOT NULL,
        label       locale_text NOT NULL,
        PRIMARY KEY (enum_class, variant, value)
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
    logger = setup_logger("tag_enum")
    tracker = ErrorTracker(logger)
    tracker.info("tag_enum pipeline started")

    conn = step_connect(tracker)
    version_name, core_hash = step_get_version(conn, tracker)
    if step_check_version(conn, version_name, core_hash, tracker):
        conn.close()
        tracker.info("tag_enum is up to date — skipping")
        return

    maps = step_discover_maps(tracker)                 # {variant: enum_class}
    enums = step_extract_enums(tracker, maps)           # {enum_class: {value: enum_name}}
    gs_maps = step_load_game_strings(tracker, maps)     # {variant: {enum_name: GLOBAL_KEY}}
    global_txts = step_load_global_txts(tracker)        # {locale: {GLOBAL_KEY: text}}

    step_write(conn, maps, enums, gs_maps, global_txts, tracker)
    step_write_meta(conn, version_name, core_hash, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection + DDL ──────────────────────────────────────────────

def step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "tag_enum 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute(DDL_LOCALE_TEXT_TYPE)
        cur.execute(DDL_TAG_ENUM)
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
                      "tag_enum 失败", "version 表为空，请先运行 version 管道")

    version_name, core_hash = row
    tracker.info(f"Version: {version_name} ({core_hash})")
    return version_name, core_hash


# ── Step 2b: version check ───────────────────────────────────────────────────

def step_check_version(conn, version_name, core_hash, tracker):
    """Check if tag_enum is already up to date. Returns True to skip."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT version_name, core_hash FROM pipeline_meta WHERE table_name = 'tag_enum'"
        )
        row = cur.fetchone()

    if row is None:
        tracker.info("tag_enum: first run, no pipeline_meta record")
        return False

    meta_version, meta_hash = row
    if meta_version == version_name and meta_hash == core_hash:
        tracker.info(f"tag_enum already up to date ({version_name} / {core_hash})")
        return True

    tracker.info(f"tag_enum outdated — meta: {meta_version} / {meta_hash}, "
                 f"current: {version_name} / {core_hash}")
    return False


# ── Step 3: discover s_*Names maps ───────────────────────────────────────────

def step_discover_maps(tracker):
    """Discover all s_*Names → enum_class mappings from GameStrings.cs."""
    tracker.info("Discovering s_*Names maps from GameStrings.cs...")
    result = game_strings.discover_maps()
    if game_strings.is_error(result):
        tracker.fatal(f"discover_maps() failed: {game_strings.error_message(result)}",
                      "tag_enum 失败", f"GameStrings.cs 扫描失败: {game_strings.error_message(result)}")

    tracker.info(f"Discovered {len(result)} maps across {len(set(result.values()))} enum classes")
    for variant, enum_class in sorted(result.items()):
        tracker.info(f"  {variant} → {enum_class}")
    return result


# ── Step 4: extract enums ────────────────────────────────────────────────────

def step_extract_enums(tracker, maps):
    """Extract all unique enum classes via enum_extractor.

    Returns {enum_class: {value: enum_name}} dict.
    """
    tracker.info("Extracting enums...")
    enum_classes = sorted(set(maps.values()))
    enums = {}

    for ec in enum_classes:
        result = enum_extractor.extract(ec)
        if enum_extractor.is_error(result):
            tracker.error(f"enum_extractor({ec}) failed: {enum_extractor.error_message(result)}"
                          f" — all variants of {ec} will be skipped")
            continue
        enums[ec] = result
        tracker.info(f"  {ec}: {len(result)} values")

    if not enums:
        tracker.fatal("All enum_extractor calls failed — no enum data available",
                      "tag_enum 失败", "所有枚举提取均失败")

    tracker.info(f"Extracted {len(enums)}/{len(enum_classes)} enum classes")
    return enums


# ── Step 5: load game string maps ────────────────────────────────────────────

def step_load_game_strings(tracker, maps):
    """Load each variant's enum_name → GLOBAL_KEY map from GameStrings.cs.

    Returns {variant: {enum_name: GLOBAL_KEY}} dict.
    """
    tracker.info("Loading game string maps...")
    gs_maps = {}

    for variant in sorted(maps):
        result = game_strings.load_map(variant)
        if game_strings.is_error(result):
            tracker.error(f"game_strings.load_map({variant}) failed: "
                          f"{game_strings.error_message(result)} — variant skipped")
            continue
        gs_maps[variant] = result
        tracker.info(f"  {variant}: {len(result)} entries")

    return gs_maps


# ── Step 6: load 14 locale GLOBAL.txt ────────────────────────────────────────

def step_load_global_txts(tracker):
    """Load GLOBAL.txt for all 14 locales.

    Returns {locale: {GLOBAL_KEY: text}} dict.
    """
    tracker.info("Loading 14 locale GLOBAL.txt files...")
    from src.infra.strings import strings

    global_txts = {}
    for loc in LOCALES:
        result = strings.load(loc, "GLOBAL")
        if strings.is_error(result):
            tracker.error(f"GLOBAL.txt not available for locale '{loc}': "
                          f"{strings.error_message(result)}"
                          f" — all translations for this locale will fall back to enum_name")
            global_txts[loc] = {}
        else:
            global_txts[loc] = result
    return global_txts


# ── Step 7: TRUNCATE + INSERT ────────────────────────────────────────────────

def step_write(conn, maps, enums, gs_maps, global_txts, tracker):
    """Assemble locale_text for each (enum_class, variant, value) and write to PG."""
    tracker.info("Writing tag_enum table...")

    missed = {}        # GLOBAL_KEY → set of missing locales
    value_lines = []

    for variant in sorted(maps):
        enum_class = maps[variant]

        # Skip if enum_class extraction failed
        if enum_class not in enums:
            tracker.info(f"  Skipping {variant}: enum_class {enum_class} not extracted")
            continue

        # Skip if variant's game strings map failed
        if variant not in gs_maps:
            tracker.info(f"  Skipping {variant}: game strings map not loaded")
            continue

        enum_dict = enums[enum_class]
        gs_map = gs_maps[variant]

        for value in sorted(enum_dict):
            enum_name = enum_dict[value]
            global_key = gs_map.get(enum_name)  # None if not in map

            label_lt = _build_lt(global_txts, global_key, enum_name, missed)
            value_lines.append(f"('{_pg_escape(enum_class)}','{_pg_escape(variant)}',"
                               f"{value},{label_lt})")

    # Report missed GLOBAL_KEYs
    if missed:
        tracker.warn(f"{len(missed)} GLOBAL_KEYs not found in one or more locales")
        for global_key, locales in sorted(missed.items()):
            if len(locales) == 14:
                tracker.warn(f"  {global_key}: all 14 locales")
            else:
                tracker.warn(f"  {global_key}: missing in {', '.join(sorted(locales))}")

    if not value_lines:
        tracker.fatal("No rows to write — all enums and variants failed",
                      "tag_enum 失败", "无数据可写入，所有枚举和 variant 均提取失败")

    try:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE tag_enum")
            sql = ("INSERT INTO tag_enum (enum_class, variant, value, label) VALUES "
                   + ",".join(value_lines))
            cur.execute(sql)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    # Verify
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM tag_enum")
        count = cur.fetchone()[0]

    if count == 0:
        tracker.fatal("tag_enum table is empty after write — unexpected",
                      "tag_enum 失败", "tag_enum 写入后为空")

    tracker.info(f"Written {count} rows to tag_enum")


def _build_lt(global_txts, global_key, enum_name, missed):
    """Build a locale_text SQL expression.

    Fallback chain for each locale:
      1. If global_key is None/empty → use enum_name
      2. Look up global_key in global_txts[locale]
      3. If found and non-empty → use the translation
      4. Otherwise → use enum_name (NEVER fall back to GLOBAL_KEY)

    Missed keys are tracked in the ``missed`` dict for reporting.
    """
    def getter(loc):
        if not global_key:
            return enum_name
        val = global_txts[loc].get(global_key)
        if val:
            return val
        missed.setdefault(global_key, set()).add(loc)
        return enum_name

    return build_locale_text(getter)


# ── Step 8: write pipeline_meta ──────────────────────────────────────────────

def step_write_meta(conn, version_name, core_hash, tracker):
    tracker.info("Writing pipeline_meta...")
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO pipeline_meta (table_name, version_name, core_hash, refreshed_at) "
            "VALUES ('tag_enum', %s, %s, now()) "
            "ON CONFLICT (table_name) DO UPDATE SET "
            "    version_name = EXCLUDED.version_name, "
            "    core_hash = EXCLUDED.core_hash, "
            "    refreshed_at = now()",
            (version_name, core_hash),
        )
    conn.commit()
    tracker.info("pipeline_meta updated for tag_enum")


# ── helpers ──────────────────────────────────────────────────────────────────

def _pg_escape(s):
    return s.replace("'", "''")
