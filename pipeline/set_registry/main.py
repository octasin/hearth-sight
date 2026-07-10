"""set_registry pipeline — extract set metadata, resolve Chinese names, derive is_wild/is_standard.

11-step pipeline. See specs/pipeline/set_registry/spec.md for the full design.
"""

import os
import re
import tomllib

import psycopg2

from src.infra.dbf import dbf
from src.infra.enum_extractor import enum_extractor
from src.infra.game_strings import game_strings
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry
from src.infra.strings import strings

STORE_PATH = "config/set_registry.toml"
ROTATE_YEAR = 2026

# Hardcoded set IDs excluded from wild per game logic
WILD_EXCLUDED_SET_IDS = {17, 1586, 1705}

# GLUE.txt keys for year names
GLUE_EVEN_YEAR_KEY = "GLUE_SET_ROTATION_EVEN_YEAR"
GLUE_ODD_YEAR_KEY = "GLUE_SET_ROTATION_ODD_YEAR"


# ── main ────────────────────────────────────────────────────────────────────────

def main():
    logger = setup_logger("set_registry")
    tracker = ErrorTracker(logger)

    # Step 1: version detection
    version_id, version_name, core_hash_value = _step1_version(tracker)
    if version_id is None:
        return

    # Step 2: load existing records
    old_is_wild, old_names = _step2_load_existing(tracker)

    # Step 3: extract CARD_SET
    card_set_records = _step3_card_set(tracker)

    # Step 4: extract EventMap
    event_map = _step4_event_map(tracker)

    # Step 5: extract TAG_CARD_SET enum
    tag_card_set = _step5_tag_card_set(tracker)

    # Step 6: parse s_cardSetNames
    card_set_names = _step6_card_set_names(tracker)

    # Step 7: load GLOBAL.txt
    global_txt = _step7_global(tracker)

    # Step 8: resolve Chinese names
    resolved_names = _step8_resolve_names(tracker, card_set_records, tag_card_set,
                                          card_set_names, global_txt)

    # Step 9: load year names
    even_year_name, odd_year_name = _step9_year_names(tracker)

    # Step 10: build set entries
    sets = _step10_build(tracker, card_set_records, tag_card_set, event_map,
                         resolved_names, old_is_wild, old_names)

    # Step 11: write TOML
    _step11_write(tracker, sets, version_name, core_hash_value, even_year_name, odd_year_name)

    tracker.summary_and_exit()


# ── Step 1: version detection ───────────────────────────────────────────────────

def _step1_version(tracker):
    """Check PG version table. Return (version_id, version_name, core_hash) or (None, None, None) if skip."""
    tracker.info("Step 1: version detection")

    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "set_registry 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute("SELECT id, version_name, core_hash FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
    conn.close()

    if row is None:
        tracker.fatal("No version row — run version pipeline first",
                      "set_registry 失败", "version 表为空，请先运行 version 管道")

    version_id, version_name, core_hash_value = row
    tracker.info(f"Latest version: id={version_id} name={version_name} hash={core_hash_value}")

    if os.path.exists(STORE_PATH):
        try:
            with open(STORE_PATH, "rb") as f:
                existing = tomllib.load(f)
            meta = existing.get("metadata", {})
            if meta.get("version") == version_name and meta.get("core_hash") == core_hash_value:
                tracker.info(f"Already processed — version {version_name} + core_hash match, skipping")
                return None, None, None
        except (tomllib.TOMLDecodeError, OSError):
            tracker.info("Existing set_registry.toml unreadable — reprocessing")

    return version_id, version_name, core_hash_value


# ── Step 2: load existing records ───────────────────────────────────────────────

def _step2_load_existing(tracker):
    """Parse existing set_registry.toml, extract {set_id: is_wild} and {set_id: name} for human-field protection."""
    tracker.info("Step 2: loading existing records")

    old_is_wild = {}
    old_names = {}

    if not os.path.exists(STORE_PATH):
        tracker.info("No existing set_registry.toml — first run")
        return old_is_wild, old_names

    try:
        with open(STORE_PATH, "rb") as f:
            data = tomllib.load(f)
    except (tomllib.TOMLDecodeError, OSError) as e:
        tracker.info(f"Cannot parse existing set_registry.toml: {e} — treating as first run")
        return old_is_wild, old_names

    raw_sets = data.get("set", {})
    for key, entry in raw_sets.items():
        sid = int(key)
        if "is_wild" in entry:
            old_is_wild[sid] = entry["is_wild"]
        name = entry.get("name", "")
        if name:
            old_names[sid] = name

    tracker.info(f"Loaded {len(old_is_wild)} is_wild values, {len(old_names)} non-empty names")
    return old_is_wild, old_names


# ── Step 3: extract CARD_SET ────────────────────────────────────────────────────

def _step3_card_set(tracker):
    """dbf.read_records("CARD_SET") → list of records. is_error → fatal."""
    tracker.info("Step 3: extracting CARD_SET")

    records = dbf.read_records("CARD_SET")
    if dbf.is_error(records):
        tracker.fatal(f"CARD_SET: {dbf.error_message(records)}",
                      "set_registry 失败", f"CARD_SET asset 读取失败: {dbf.error_message(records)}")

    tracker.info(f"CARD_SET: {len(records)} records")
    return records


# ── Step 4: extract EventMap ────────────────────────────────────────────────────

def _step4_event_map(tracker):
    """dbf.read_event_map() → {event_id: event_key}. is_error → error, return empty."""
    tracker.info("Step 4: extracting EventMap")

    event_map = dbf.read_event_map()
    if dbf.is_error(event_map):
        tracker.error(f"EventMap: {dbf.error_message(event_map)} — standard_event will be empty")
        return {}

    tracker.info(f"EventMap: {len(event_map)} entries")
    return event_map


# ── Step 5: extract TAG_CARD_SET enum ───────────────────────────────────────────

def _step5_tag_card_set(tracker):
    """enum_extractor.extract("TAG_CARD_SET") → {set_id: "ENUM_NAME"}. is_error → fatal."""
    tracker.info("Step 5: extracting TAG_CARD_SET enum")

    result = enum_extractor.extract("TAG_CARD_SET")
    if enum_extractor.is_error(result):
        tracker.fatal(f"TAG_CARD_SET extraction failed: {enum_extractor.error_message(result)}",
                      "set_registry 失败", f"TAG_CARD_SET 枚举提取失败: {enum_extractor.error_message(result)}")

    tracker.info(f"TAG_CARD_SET: {len(result)} entries")
    return result


# ── Step 6: parse s_cardSetNames ────────────────────────────────────────────────

def _step6_card_set_names(tracker):
    """game_strings.load_map("s_cardSetNames") → {enum_name: GLOBAL_KEY}. is_error → error, return {}."""
    tracker.info("Step 6: parsing s_cardSetNames")

    result = game_strings.load_map("s_cardSetNames")
    if game_strings.is_error(result):
        tracker.error(f"s_cardSetNames: {game_strings.error_message(result)} — names will default to empty")
        return {}

    tracker.info(f"s_cardSetNames: {len(result)} entries")
    return result


# ── Step 7: load GLOBAL.txt ─────────────────────────────────────────────────────

def _step7_global(tracker):
    """strings.load("zhCN", "GLOBAL") → {TAG: TEXT}. is_error → error, return {}."""
    tracker.info("Step 7: loading GLOBAL.txt")

    result = strings.load("zhCN", "GLOBAL")
    if strings.is_error(result):
        tracker.error(f"GLOBAL.txt: {strings.error_message(result)} — Chinese names will default to empty")
        return {}

    tracker.info(f"GLOBAL.txt: {len(result)} entries")
    return result


# ── Step 8: resolve Chinese names ───────────────────────────────────────────────

def _step8_resolve_names(tracker, card_set_records, tag_card_set, card_set_names, global_txt):
    """Three-level lookup: m_ID → TAG_CARD_SET enum → s_cardSetNames → GLOBAL.txt → Chinese name."""
    tracker.info("Step 8: resolving Chinese names")

    resolved = {}
    for rec in card_set_records:
        sid = rec.get("m_ID")
        if sid is None:
            continue

        enum_name = tag_card_set.get(sid)
        if enum_name is None:
            resolved[sid] = ""
            continue

        global_key = card_set_names.get(enum_name)
        if global_key is None:
            resolved[sid] = ""
            continue

        name = global_txt.get(global_key, "")
        resolved[sid] = name

    tracker.info(f"Resolved {sum(1 for n in resolved.values() if n)} non-empty Chinese names out of {len(resolved)} sets")
    return resolved


# ── Step 9: load year names ─────────────────────────────────────────────────────

def _step9_year_names(tracker):
    """strings.load("zhCN", "GLUE") → even/odd year names. is_error → error, return ("", "")."""
    tracker.info("Step 9: loading year names")

    glue_txt = strings.load("zhCN", "GLUE")
    if strings.is_error(glue_txt):
        tracker.error(f"GLUE.txt: {strings.error_message(glue_txt)} — year names will be empty")
        return "", ""

    even_name = glue_txt.get(GLUE_EVEN_YEAR_KEY, "")
    odd_name = glue_txt.get(GLUE_ODD_YEAR_KEY, "")
    tracker.info(f"Year names: even='{even_name}' odd='{odd_name}'")
    return even_name, odd_name


# ── Step 10: build set entries ──────────────────────────────────────────────────

def _step10_build(tracker, card_set_records, tag_card_set, event_map,
                  resolved_names, old_is_wild, old_names):
    """Build set entries with auto-field mapping, human-field protection, is_wild/is_standard derivation."""
    tracker.info("Step 10: building set entries")

    # Sort by m_ID ascending
    sorted_records = sorted(card_set_records, key=lambda r: r.get("m_ID", 0))

    sets = {}
    for rec in sorted_records:
        sid = rec.get("m_ID")
        if sid is None:
            continue

        entry = {}

        # ── Auto fields (always overwrite) ──

        # enum_name from TAG_CARD_SET
        enum_name = tag_card_set.get(sid)
        if enum_name is not None:
            entry["enum_name"] = enum_name

        entry["release_order"] = rec.get("m_releaseOrder", 0)
        entry["is_collectible"] = rec.get("m_isCollectible", 0) == 1
        entry["is_expansion"] = rec.get("m_isExpansionCardSet", 0) == 1
        entry["craftable_when_wild"] = rec.get("m_craftableWhenWild", 0) == 1

        # Resolve event keys via EventMap
        set_filter_event_id = rec.get("m_setFilterEvent", 0)
        standard_event_id = rec.get("m_standardEvent", 0)
        set_filter_event = event_map.get(set_filter_event_id, "")
        standard_event = event_map.get(standard_event_id, "")

        entry["set_filter_event"] = set_filter_event
        entry["standard_event"] = standard_event

        # ── Human field: name ──
        resolved_name = resolved_names.get(sid, "")
        if resolved_name:
            entry["name"] = resolved_name
        else:
            fallback_name = old_names.get(sid, "")
            entry["name"] = fallback_name

        # ── Human field: is_wild ──
        if sid in old_is_wild:
            entry["is_wild"] = old_is_wild[sid]
        else:
            entry["is_wild"] = _derive_is_wild(sid, entry)

        # ── Human field: is_standard ──
        is_standard = _derive_is_standard(standard_event)
        if is_standard is not None:
            entry["is_standard"] = is_standard

        sets[sid] = entry

    tracker.info(f"Built {len(sets)} set entries")
    return sets


def _derive_is_wild(sid, entry):
    """Derive is_wild default for new sets. Mimics CollectionManager.GetDisplayableCardSets()."""
    if not entry.get("is_collectible", False):
        return False
    if sid in WILD_EXCLUDED_SET_IDS:
        return False
    if entry.get("set_filter_event", "") == "never":
        return False
    return True


_IS_STANDARD_PATTERN = re.compile(r"^(pre|post)_set_rotation_(\d{4})$")


def _derive_is_standard(standard_event):
    """Derive is_standard from standard_event pattern. Returns True/False/None (None = omit field)."""
    if not standard_event:
        return None

    if standard_event == "always":
        return True
    if standard_event == "never":
        return False

    m = _IS_STANDARD_PATTERN.match(standard_event)
    if not m:
        return None

    prefix, year_str = m.group(1), m.group(2)
    year = int(year_str)

    if prefix == "pre":
        return year > ROTATE_YEAR
    else:  # post
        return year <= ROTATE_YEAR


# ── Step 11: write TOML ─────────────────────────────────────────────────────────

def _step11_write(tracker, sets, version_name, core_hash_value, even_year_name, odd_year_name):
    """Write set_registry.toml atomically (tmp + os.replace)."""
    tracker.info("Step 11: writing set_registry.toml")

    content = _format_toml(version_name, core_hash_value, even_year_name, odd_year_name, sets)

    tmp_path = STORE_PATH + ".tmp"
    os.makedirs(os.path.dirname(STORE_PATH) or ".", exist_ok=True)
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(content)
    os.replace(tmp_path, STORE_PATH)

    tracker.info(f"Written {len(sets)} sets to {STORE_PATH}")


# ── TOML formatting ─────────────────────────────────────────────────────────────
# Functions imported from shared module (deduped from tag_registry)

from src.infra.toml_format import escape_str as _escape_str, format_toml_value as _format_toml_value  # noqa: E402


# Field order per format.md: name, is_wild, is_standard (human)
# then enum_name, release_order, is_collectible, is_expansion,
# craftable_when_wild, set_filter_event, standard_event (auto)
_HUMAN_FIELDS = ["name", "is_wild", "is_standard"]
_AUTO_FIELDS = ["enum_name", "release_order", "is_collectible", "is_expansion",
                "craftable_when_wild", "set_filter_event", "standard_event"]


def _format_toml(version_name, core_hash_value, even_year_name, odd_year_name, sets):
    lines = []

    # [metadata]
    lines.append("[metadata]")
    lines.append(f'version = {_format_toml_value(version_name)}')
    lines.append(f'core_hash = {_format_toml_value(core_hash_value)}')
    lines.append(f'rotate_year = {ROTATE_YEAR}')
    lines.append(f'even_year_name = {_format_toml_value(even_year_name)}')
    lines.append(f'odd_year_name = {_format_toml_value(odd_year_name)}')
    lines.append("")

    # [set.<id>] — sorted by ID ascending
    for sid in sorted(sets, key=int):
        entry = sets[sid]
        lines.append(f"[set.{sid}]")

        for field in _HUMAN_FIELDS:
            if field in entry:
                lines.append(f"{field} = {_format_toml_value(entry[field])}")

        for field in _AUTO_FIELDS:
            if field in entry:
                lines.append(f"{field} = {_format_toml_value(entry[field])}")

        lines.append("")

    return "\n".join(lines)
