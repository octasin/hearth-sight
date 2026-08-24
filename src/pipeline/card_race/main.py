"""card_race pipeline — import CARD_RACE into PG card_race table.

Pure mapping table: race_id → tag_id + sort_order.
Race names are resolved via tag_enum WHERE enum_class='TAG_RACE' AND variant='s_raceNames'.
"""

import re
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_values

from src.infra.dbf import dbf
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import ensure_pipeline_meta, pipeline_meta_is_fresh, upsert_pipeline_meta, get_pg_connection_with_retry

DDL_CARD_RACE = """
    DROP TABLE IF EXISTS card_race;
    CREATE TABLE card_race (
        race_id    INTEGER PRIMARY KEY,
        tag_id     INTEGER NOT NULL,
        sort_order INTEGER NOT NULL DEFAULT -1
    )
"""

DDL_BACON_SUBSET_RACE = """
    DROP TABLE IF EXISTS bacon_subset_race;
    CREATE TABLE bacon_subset_race (
        subset_tag_id INTEGER PRIMARY KEY,
        race_id       INTEGER NOT NULL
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
    subset_map = step_extract_subset_map(tracker)
    step_write(conn, records, sort_order_map, tracker)
    step_write_bacon_subset(conn, subset_map, tracker)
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
                      "card_race 失败", "version 表为空，请先运行 version 管道")

    version_name, core_hash = row
    tracker.info(f"Version: {version_name} ({core_hash})")
    return version_name, core_hash


# ── Step 2b: version check ────────────────────────────────────────────────────

def step_check_version(conn, version_name, core_hash, tracker):
    """Check if card_race + bacon_subset_race are up to date. Returns True to skip."""
    if (pipeline_meta_is_fresh(conn, "card_race", version_name, core_hash)
            and pipeline_meta_is_fresh(conn, "bacon_subset_race", version_name, core_hash)):
        tracker.info(f"card_race + bacon_subset_race already up to date ({version_name} / {core_hash})")
        return True
    tracker.info(f"card_race: will refresh ({version_name} / {core_hash})")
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


# ── Step 3b: extract BACON_SUBSET → race mapping from full_cs ───────────────

_DICT_BLOCK_RE = re.compile(
    r"Dictionary<GAME_TAG,\s*TAG_RACE>\s*\w+\s*=\s*new\s+Dictionary<GAME_TAG,\s*TAG_RACE>\s*\{(.+?)\};",
    re.DOTALL,
)
_PAIR_RE = re.compile(r"GAME_TAG\.(\w+),\s*TAG_RACE\.(\w+)")


def _load_enum_names(path: Path, tracker) -> dict[str, int]:
    """C# enum 文件 → {name: value}。"""
    text = path.read_text(encoding="utf-8")
    return {m.group(1): int(m.group(2))
            for m in re.finditer(r"^\t(\w+)\s*=\s*(\d+),", text, re.M)}


def step_extract_subset_map(tracker) -> dict[int, int]:
    """Extract s_raceSubsetToRaceTable (EntityBase.cs) → {subset_tag_id: race_id}.

    守卫：字典块恰 1 个；每对名字必须解析；GAME_TAG 中 BACON_SUBSET_* 全覆盖
    （孤儿 warning = 新种族半上线窗口，如 DRAENEI 先进枚举未进字典）。
    语义依据：docs/specs/schema/pg/bacon_subset_race.md。
    """
    tracker.info("Extracting BACON_SUBSET→race mapping from EntityBase.cs...")
    entity_base = FULL_CS / "EntityBase.cs"
    if not entity_base.exists():
        tracker.error(f"{entity_base} not found — run full_cs pipeline first. "
                      f"bacon_subset_race will be empty")
        return {}

    blocks = _DICT_BLOCK_RE.findall(entity_base.read_text(encoding="utf-8"))
    if len(blocks) != 1:
        tracker.error(f"Expected exactly 1 Dictionary<GAME_TAG, TAG_RACE> block, "
                      f"got {len(blocks)} — bacon_subset_race will be empty")
        return {}
    pairs = _PAIR_RE.findall(blocks[0])
    if not pairs:
        tracker.error("Subset dictionary block found but no pairs parsed — "
                      "bacon_subset_race will be empty")
        return {}

    game_tag = _load_enum_names(FULL_CS / "GAME_TAG.cs", tracker)
    tag_race = _load_enum_names(FULL_CS / "TAG_RACE.cs", tracker)

    mapping: dict[int, int] = {}
    for gname, rname in pairs:
        if gname not in game_tag or rname not in tag_race:
            tracker.error(f"Subset pair {gname}->{rname} not resolvable in "
                          f"GAME_TAG.cs/TAG_RACE.cs — bacon_subset_race will be empty")
            return {}
        mapping[game_tag[gname]] = tag_race[rname]

    orphans = sorted(v for k, v in game_tag.items()
                     if k.startswith("BACON_SUBSET_") and v not in mapping)
    if orphans:
        tracker.warn(f"BACON_SUBSET_* in GAME_TAG.cs but not in dictionary "
                     f"(half-shipped race?): {orphans}")

    tracker.info(f"Extracted {len(mapping)} subset→race pairs")
    return mapping




# ── Step 4: TRUNCATE + INSERT ────────────────────────────────────────────────

def step_write(conn, records, sort_order_map, tracker):
    tracker.info("Writing card_race table...")

    rows = [(rec["m_ID"], rec["m_isRaceTagId"], sort_order_map.get(rec["m_ID"], -1))
            for rec in records]

    try:
        with conn.cursor() as cur:
            cur.execute(DDL_CARD_RACE)
            if rows:
                execute_values(cur,
                    "INSERT INTO card_race (race_id, tag_id, sort_order) VALUES %s",
                    rows)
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


def step_write_bacon_subset(conn, subset_map, tracker):
    """DROP + CREATE + INSERT bacon_subset_race（spec: bacon_subset_race.md）。"""
    tracker.info("Writing bacon_subset_race table...")
    rows = sorted(subset_map.items())
    try:
        with conn.cursor() as cur:
            cur.execute(DDL_BACON_SUBSET_RACE)
            if rows:
                execute_values(cur,
                    "INSERT INTO bacon_subset_race (subset_tag_id, race_id) VALUES %s",
                    rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM bacon_subset_race")
        count = cur.fetchone()[0]

    if count == 0:
        tracker.warn("bacon_subset_race is empty after write — extraction failed? "
                     "(search ordering falls back to no-op)")
    tracker.info(f"Written {count} rows to bacon_subset_race")


# ── Step 5: write pipeline_meta ──────────────────────────────────────────────

def step_write_meta(conn, version_name, core_hash, tracker):
    tracker.info("Writing pipeline_meta...")
    upsert_pipeline_meta(conn, "card_race", version_name, core_hash)
    upsert_pipeline_meta(conn, "bacon_subset_race", version_name, core_hash)
    tracker.info("pipeline_meta updated for card_race + bacon_subset_race")
