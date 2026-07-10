"""tag_registry pipeline — auto-discover tags, infer metadata, validate annotations.

9-step pipeline. See specs/pipeline/tag_registry/spec.md for the full design.
"""

import os
import tomllib

import psycopg2

from src.infra.toml_format import escape_str as _escape_str, format_toml_value as _format_toml_value

from src.infra.dbf import dbf
from src.infra.enum_extractor import enum_extractor
from src.infra.game_strings import game_strings
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry
from src.infra.strings import strings

STORE_PATH = "config/tag_registry.toml"

# (metadata_key, game_strings_map_var, enum_type, global_prefix)
METADATA_KEYS = [
    ("class",              "s_classNames",              "TAG_CLASS",           "CLASS"),
    ("minion_type",        "s_raceNames",               "TAG_RACE",            "RACE"),
    ("rarity",             "s_rarityNames",             "TAG_RARITY",          "RARITY"),
    ("card_type",          "s_cardTypeNames",           "TAG_CARDTYPE",        "CARDTYPE"),
    ("spell_school",       "s_spellSchoolNames",        "TAG_SPELL_SCHOOL",    "SPELL_SCHOOL"),
    ("role",               "s_roleNames",               "TAG_ROLE",            "ROLE"),
    ("premium",            "s_premiumNames",            "TAG_PREMIUM",         "COLLECTION"),
    ("mercenary_faction",  "s_mercenaryFactionNames",   "TAG_LETTUCE_FACTION", "LETTUCE_FACTION"),
]

# ── main ────────────────────────────────────────────────────────────────────────

def main():
    logger = setup_logger("tag_registry")
    tracker = ErrorTracker(logger)

    # Step 1: version detection
    version_id, version_name, core_hash_value = _step1_version(tracker)
    if version_id is None:
        return

    # Step 2: load existing annotations
    old_tags, old_metadata = _step2_load_existing(tracker)

    # Step 3: GAME_TAG → tag skeleton
    tags, seen_in_game_tag, status_changed = _step3_game_tag(tracker, old_tags, version_name)

    # Step 4: metadata extraction (builds NEW metadata, separate from old_metadata)
    metadata = _step4_metadata(tracker, old_metadata)

    # Step 5: CARD_RACE → race_id
    seen_in_card_race, sc5 = _step5_card_race(tracker, tags, metadata, version_name)
    status_changed |= sc5

    # Step 6: KEYWORD_TEXT → keyword_text
    seen_in_keyword_text, sc6 = _step6_keyword_text(tracker, tags, version_name, seen_in_card_race)
    status_changed |= sc6

    # Step 7: CARD_TAG layer
    conn = _get_pg_conn(tracker)
    seen_in_card_tag, sc7 = _step7_card_tag(
        tracker, conn, version_id, tags, old_metadata,
        version_name, seen_in_game_tag, seen_in_card_race, seen_in_keyword_text,
    )
    status_changed |= sc7
    conn.close()

    # Step 8: finalize status for tags whose status wasn't explicitly changed
    _step8_finalize(tags, version_name, status_changed)

    # Step 9: atomic write
    _step9_write(tracker, tags, metadata, version_name, core_hash_value)

    tracker.summary_and_exit()


# ── Step 1: version detection ───────────────────────────────────────────────────

def _step1_version(tracker):
    """Check PG version table. Return (version_id, version_name, core_hash) or (None, None, None) if skip."""
    tracker.info("Step 1: version detection")

    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "tag_registry 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute("SELECT id, version_name, core_hash FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
    conn.close()

    if row is None:
        tracker.fatal("No version row — run version pipeline first",
                      "tag_registry 失败", "version 表为空，请先运行 version 管道")

    version_id, version_name, core_hash_value = row
    tracker.info(f"Latest version: id={version_id} name={version_name} hash={core_hash_value}")

    # Check if already processed
    if os.path.exists(STORE_PATH):
        try:
            with open(STORE_PATH, "rb") as f:
                existing = tomllib.load(f)
            meta = existing.get("metadata", {})
            if meta.get("version") == version_name and meta.get("core_hash") == core_hash_value:
                tracker.info(f"Already processed — version {version_name} + core_hash match, skipping")
                return None, None, None
        except (tomllib.TOMLDecodeError, OSError):
            tracker.info("Existing tag_registry.toml unreadable — reprocessing")

    return version_id, version_name, core_hash_value


# ── Step 2: load existing annotations ───────────────────────────────────────────

def _step2_load_existing(tracker):
    """Parse existing tag_registry.toml, preprocess defaults. Return (tags, metadata)."""
    tracker.info("Step 2: loading existing annotations")

    tags = {}
    metadata = {}

    if not os.path.exists(STORE_PATH):
        tracker.info("No existing tag_registry.toml — first run")
        return tags, metadata

    try:
        with open(STORE_PATH, "rb") as f:
            data = tomllib.load(f)
    except (tomllib.TOMLDecodeError, OSError) as e:
        tracker.info(f"Cannot parse existing tag_registry.toml: {e} — treating as first run")
        return tags, metadata

    # Parse tags
    raw_tags = data.get("tags", {})
    for key, tag in raw_tags.items():
        tid = int(key)
        # Preprocess: type missing/null → "unknown", name missing → ""
        normalized = dict(tag)
        if "type" not in normalized or normalized["type"] is None:
            normalized["type"] = "unknown"
        if "name" not in normalized or normalized["name"] is None:
            normalized["name"] = ""
        tags[tid] = normalized

    # Parse metadata
    raw_meta = data.get("metadata", {})
    metadata["version"] = raw_meta.get("version", "")
    metadata["core_hash"] = raw_meta.get("core_hash", "")

    for key_name, _, _, _ in METADATA_KEYS:
        if key_name in raw_meta:
            section = raw_meta[key_name]
            if isinstance(section, dict):
                # values layer: filter out "fallback" sub-table key
                metadata[key_name] = {int(k): v for k, v in section.items() if k != "fallback"}
                # fallback layer: tomllib merges [metadata.class.fallback] into
                # raw_meta["class"]["fallback"]
                fb = section.get("fallback")
                if isinstance(fb, dict):
                    metadata[f"{key_name}.fallback"] = {int(k): v for k, v in fb.items()}

    tracker.info(f"Loaded {len(tags)} tags, metadata keys: {[k for k in metadata if not k.startswith('_')]}")
    return tags, metadata


# ── Step 3: GAME_TAG → tag skeleton ─────────────────────────────────────────────

def _step3_game_tag(tracker, old_tags, version_name):
    """Extract GAME_TAG enum, build tag skeletons. Return (tags, seen_set, status_changed_set)."""
    tracker.info("Step 3: GAME_TAG → tag skeleton")

    result = enum_extractor.extract("GAME_TAG")
    if enum_extractor.is_error(result):
        tracker.fatal(f"GAME_TAG extraction failed: {enum_extractor.error_message(result)}",
                      "tag_registry 失败", f"GAME_TAG 枚举提取失败: {enum_extractor.error_message(result)}")

    tags = dict(old_tags)
    seen_in_game_tag = set()
    status_changed = set()

    for tag_id, enum_name in result.items():
        seen_in_game_tag.add(tag_id)
        is_new = tag_id not in tags

        if is_new:
            tags[tag_id] = {
                "name": "",
                "type": "unknown",
                "game_tag_name": enum_name,
                "status": "new",
                "first_seen_version": version_name,
            }
            status_changed.add(tag_id)
        else:
            tag = tags[tag_id]
            tag["game_tag_name"] = enum_name
            # Retired → review
            if tag.get("status") == "retired":
                tag["status"] = "review"
                tag["review_reason"] = "已退役 tag 重新出现"
                status_changed.add(tag_id)

        # Generate/refresh aliases
        aliases = _build_aliases(enum_name, tags[tag_id].get("aliases", []))
        tags[tag_id]["aliases"] = aliases

    tracker.info(f"GAME_TAG: {len(result)} enum entries, {len(tags)} total tags")
    return tags, seen_in_game_tag, status_changed


def _build_aliases(enum_name, existing_aliases):
    """Generate aliases: [lower, UPPER] + preserve human-added entries, dedupe."""
    base = []
    lower = enum_name.lower()
    upper = enum_name.upper()
    if lower not in base:
        base.append(lower)
    if upper not in base:
        base.append(upper)

    # Preserve human-added entries (entries not auto-generated)
    auto_set = {lower, upper}
    preserved = [a for a in existing_aliases if a not in auto_set]

    result = base + preserved
    # Dedupe while preserving order
    seen = set()
    deduped = []
    for a in result:
        if a not in seen:
            seen.add(a)
            deduped.append(a)
    return deduped


# ── Step 4: metadata extraction ─────────────────────────────────────────────────

def _step4_metadata(tracker, old_metadata):
    """Extract 8 metadata keys via enum → GameStrings → GLOBAL.txt chain. Return new metadata dict."""
    tracker.info("Step 4: metadata extraction")

    # Load GLOBAL.txt once
    global_txt = strings.load("zhCN", "GLOBAL")
    if strings.is_error(global_txt):
        tracker.error(f"GLOBAL.txt not available: {strings.error_message(global_txt)} — using enum_name fallback")
        global_txt = {}

    # GameStrings.cs available?
    gs_available = game_strings._source
    if game_strings.is_error(gs_available):
        tracker.error(f"GameStrings.cs not available: {game_strings.error_message(gs_available)} — using GLOBAL_<PREFIX>_<NAME> fallback")
        gs_available = None

    metadata = {}
    metadata["version"] = old_metadata.get("version", "")
    metadata["core_hash"] = old_metadata.get("core_hash", "")

    for key_name, map_var, enum_type, global_prefix in METADATA_KEYS:
        ok = _extract_one_metadata_key(
            tracker, metadata, old_metadata,
            key_name, map_var, enum_type, global_prefix,
            global_txt, gs_available,
        )
        if not ok:
            tracker.error(f"Metadata key '{key_name}' failed — skipping")

    return metadata


def _extract_one_metadata_key(tracker, metadata, old_metadata, key_name, map_var, enum_type, global_prefix, global_txt, gs_available):
    """Extract one metadata key. Returns True on success, False on error (skip key)."""
    # 1. enum_extractor
    enum_result = enum_extractor.extract(enum_type)
    if enum_extractor.is_error(enum_result):
        tracker.error(f"enum_extractor({enum_type}) failed: {enum_extractor.error_message(enum_result)}")
        return False

    # 2. GameStrings map (for enum_name → GLOBAL_KEY)
    gs_map = {}
    if gs_available is not None:
        gs_result = game_strings.load_map(map_var)
        if game_strings.is_error(gs_result):
            tracker.error(f"game_strings.load_map({map_var}) failed: {game_strings.error_message(gs_result)}")
            # Continue with fallback
        else:
            gs_map = gs_result

    # 3. Three-table join: enum_value → enum_name → GLOBAL_KEY → Chinese label
    values = {}
    for enum_value, enum_name in enum_result.items():
        global_key = gs_map.get(enum_name)
        if global_key is None:
            # Fallback: construct GLOBAL_<PREFIX>_<ENUM_NAME>
            global_key = f"GLOBAL_{global_prefix}_{enum_name}"

        label = global_txt.get(global_key, enum_name)
        values[enum_value] = label

    metadata[key_name] = values

    # 4. Fallback layer maintenance
    fallback_key = f"{key_name}.fallback"
    old_values = old_metadata.get(key_name, {})
    old_fallback = old_metadata.get(fallback_key, {})

    new_fallback = dict(old_fallback)

    if not old_metadata or not old_values:
        # First run: fallback = full copy of values
        new_fallback = dict(values)
    else:
        # Subsequent runs: append values that disappeared from current values
        for v, label in old_values.items():
            if v not in values and v not in new_fallback:
                new_fallback[v] = label
        # Also check old fallback for values not in current values
        for v, label in old_fallback.items():
            if v not in values and v not in new_fallback:
                new_fallback[v] = label

    if new_fallback:
        metadata[fallback_key] = new_fallback

    return True


# ── Step 5: CARD_RACE → race_id ─────────────────────────────────────────────────

def _step5_card_race(tracker, tags, metadata, version_name):
    """Read CARD_RACE dbf asset, set race_id on matching tags. Return (seen_set, status_changed_set)."""
    tracker.info("Step 5: CARD_RACE → race_id")

    records = dbf.read_records("CARD_RACE")
    if dbf.is_error(records):
        tracker.error(f"CARD_RACE: {dbf.error_message(records)} — skipping Step 5")
        return set(), set()

    # Get TAG_RACE enum for name fallback
    tag_race_enum = enum_extractor.extract("TAG_RACE")
    if enum_extractor.is_error(tag_race_enum):
        tag_race_enum = {}

    minion_type_meta = metadata.get("minion_type", {})

    seen = set()
    status_changed = set()
    for rec in records:
        race_id = rec.get("m_ID")
        is_race_tag_id = rec.get("m_isRaceTagId")
        if is_race_tag_id is None or is_race_tag_id == 0:
            continue

        tag_id = is_race_tag_id
        seen.add(tag_id)

        if tag_id not in tags:
            tags[tag_id] = {
                "name": "",
                "type": "unknown",
                "status": "new",
                "first_seen_version": version_name,
            }
            status_changed.add(tag_id)

        tag = tags[tag_id]
        tag["race_id"] = race_id

        # Set type if unknown; ensure bool_kind invariant regardless
        if tag.get("type") == "unknown":
            tag["type"] = "bool"
        if tag.get("type") == "bool" and "bool_kind" not in tag:
            tag["bool_kind"] = "undecided"

        # Set name with fallback chain: minion_type Chinese → TAG_RACE enum name → m_ID string
        if not tag.get("name"):
            name = minion_type_meta.get(race_id) or tag_race_enum.get(race_id) or str(race_id)
            tag["name"] = name

    # Clear race_id for tags that had it but are no longer in CARD_RACE
    for tid, tag in tags.items():
        if "race_id" in tag and tid not in seen:
            del tag["race_id"]

    tracker.info(f"CARD_RACE: {len(records)} records, {len(seen)} tag IDs matched")
    return seen, status_changed


# ── Step 6: KEYWORD_TEXT → keyword_text ─────────────────────────────────────────

def _step6_keyword_text(tracker, tags, version_name, seen_in_card_race):
    """Read KEYWORD_TEXT dbf asset, set keyword_name/text on matching tags. Return (seen_set, status_changed_set)."""
    tracker.info("Step 6: KEYWORD_TEXT → keyword_text")

    records = dbf.read_records("KEYWORD_TEXT")
    if dbf.is_error(records):
        tracker.error(f"KEYWORD_TEXT: {dbf.error_message(records)} — skipping Step 6")
        return set(), set()

    # Load GLOBAL.txt for Chinese translation
    global_txt = strings.load("zhCN", "GLOBAL")
    if strings.is_error(global_txt):
        global_txt = {}

    seen = set()
    for rec in records:
        tag_id = rec.get("m_tagId")
        if tag_id is None:
            continue
        seen.add(tag_id)

    # Check overlap with CARD_RACE
    overlap = seen & seen_in_card_race
    if overlap:
        tracker.error(f"CARD_RACE ∩ KEYWORD_TEXT tag ID overlap: {sorted(overlap)} — KEYWORD_TEXT will overwrite")

    # Process KEYWORD_TEXT records
    status_changed = set()
    for rec in records:
        tag_id = rec.get("m_tagId")
        if tag_id is None:
            continue

        m_name = rec.get("m_name", "")
        m_text = rec.get("m_text", "")

        if tag_id not in tags:
            tags[tag_id] = {
                "name": "",
                "type": "unknown",
                "status": "new",
                "first_seen_version": version_name,
            }
            status_changed.add(tag_id)

        tag = tags[tag_id]

        # keyword_name with fallback: Chinese → m_name → tag_id string
        kw_name = global_txt.get(m_name) or m_name or str(tag_id)
        tag["keyword_name"] = kw_name

        # keyword_text with fallback: Chinese → m_text → tag_id string
        kw_text = global_txt.get(m_text) or m_text or str(tag_id)
        tag["keyword_text"] = kw_text

        # Set type if unknown
        if tag.get("type") == "unknown":
            tag["type"] = "bool"
            if "bool_kind" not in tag:
                tag["bool_kind"] = "undecided"

    # Remove keyword fields for tags no longer in KEYWORD_TEXT
    for tid, tag in tags.items():
        if tid not in seen:
            tag.pop("keyword_name", None)
            tag.pop("keyword_text", None)

    tracker.info(f"KEYWORD_TEXT: {len(records)} records, {len(seen)} tag IDs matched")
    return seen, status_changed


# ── Step 7: CARD_TAG layer ──────────────────────────────────────────────────────

def _step7a_card_count(conn, version_id, tags, version_name, tracker):
    """Query card_tag for tag→card_count mapping, populate tags dict with new entries."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT tag_id, COUNT(DISTINCT dbf_id) AS cnt FROM card_tag "
            "WHERE version_id = %s GROUP BY tag_id",
            (version_id,),
        )
        card_counts = {row[0]: row[1] for row in cur.fetchall()}

    if not card_counts:
        tracker.fatal("card_tag table has no data for this version",
                      "tag_registry 失败", "card_tag 表无数据")

    status_changed = set()
    for tid, cnt in card_counts.items():
        if tid in tags:
            tags[tid]["card_count"] = cnt
        else:
            tags[tid] = {
                "name": "", "type": "unknown", "status": "new",
                "first_seen_version": version_name, "card_count": cnt,
            }
            status_changed.add(tid)
    return card_counts, status_changed


def _step7b_tag_inclusion(tags, card_counts):
    """Re-activate retired tags that reappear in card_tag data."""
    seen_in_card_tag = set(card_counts.keys())
    status_changed = set()
    for tid in seen_in_card_tag:
        tag = tags[tid]
        if tag.get("status") == "retired":
            tag["status"] = "review"
            tag["review_reason"] = "已退役 tag 重新出现"
            status_changed.add(tid)
    return seen_in_card_tag, status_changed


def _step7c_validation_targets(tags, old_metadata):
    """Determine which tags need value validation, build merged metadata view.

    Returns (tags_to_validate, merged_meta, status_changed).
    """
    merged_meta = {}
    for key_name, _, _, _ in METADATA_KEYS:
        fb = old_metadata.get(f"{key_name}.fallback", {})
        vals = old_metadata.get(key_name, {})
        merged_meta[key_name] = {**fb, **vals}

    tags_to_validate = set()
    status_changed = set()

    for tid, tag in tags.items():
        status = tag.get("status", "new")
        tag_type = tag.get("type", "unknown")

        if status == "retired":
            continue
        if status in ("new", "pending") and tag_type != "unknown":
            tags_to_validate.add(tid)
        elif status in ("done", "review"):
            if tag_type == "unknown":
                tag["status"] = "pending"
                tag.pop("review_reason", None)
                status_changed.add(tid)
            else:
                tags_to_validate.add(tid)

    return tags_to_validate, merged_meta, status_changed


def _step7e_retirement(tags, seen_in_game_tag, seen_in_card_race,
                       seen_in_keyword_text, seen_in_card_tag):
    """Retire tags not seen in any data source."""
    all_seen = seen_in_game_tag | seen_in_card_race | seen_in_keyword_text | seen_in_card_tag
    status_changed = set()
    for tid, tag in tags.items():
        if tid not in all_seen:
            tag["status"] = "retired"
            tag["card_count"] = 0
            tag.pop("review_reason", None)
            status_changed.add(tid)
    return status_changed


def _step7_card_tag(tracker, conn, version_id, tags, old_metadata, version_name,
                    seen_in_game_tag, seen_in_card_race, seen_in_keyword_text):
    """card_count + inclusion + manual change detection + value validation + retirement.
    Returns (seen_in_card_tag, status_changed_set)."""
    status_changed = set()

    # 7a: card_count
    tracker.info("Step 7a: card_count")
    card_counts, changed = _step7a_card_count(conn, version_id, tags, version_name, tracker)
    status_changed |= changed

    # 7b: tag inclusion
    tracker.info("Step 7b: tag inclusion")
    seen_in_card_tag, changed = _step7b_tag_inclusion(tags, card_counts)
    status_changed |= changed

    # 7c/7d: validation targets + value validation
    tracker.info("Step 7c/7d: manual change detection + value validation")
    tags_to_validate, merged_meta, changed = _step7c_validation_targets(tags, old_metadata)
    status_changed |= changed

    if tags_to_validate:
        _validate_tags(tracker, conn, version_id, tags, merged_meta, tags_to_validate)
        status_changed |= tags_to_validate

    # 7e: retirement
    tracker.info("Step 7e: retirement")
    changed = _step7e_retirement(tags, seen_in_game_tag, seen_in_card_race,
                                 seen_in_keyword_text, seen_in_card_tag)
    status_changed |= changed

    tracker.info(f"7a: {len(card_counts)} tags with card_count")
    tracker.info(f"7b: {len(seen_in_card_tag)} tags in card_tag")
    tracker.info(f"7d: {len(tags_to_validate)} tags validated")
    tracker.info(f"7e: retired {sum(1 for t in tags.values() if t.get('status') == 'retired')} tags")

    return seen_in_card_tag, status_changed


def _fetch_tag_values(conn, version_id, tag_ids):
    """Fetch (tag_value, dbf_id) from card_tag, grouped by tag_id."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT tag_id, tag_value, dbf_id FROM card_tag "
            "WHERE version_id = %s AND tag_id = ANY(%s)",
            (version_id, list(tag_ids)),
        )
        rows = cur.fetchall()
    tag_values = {}
    for tid, val, dbf_id in rows:
        tag_values.setdefault(tid, []).append((val, dbf_id))
    return tag_values


def _check_type_violations(tag_type, tag, distinct_values, merged_meta):
    """Return list of type-violation reason strings for a single tag."""
    reasons = []

    if tag_type == "enum":
        enum_ref = tag.get("enum_ref")
        known_values = set(merged_meta.get(enum_ref, {}).keys()) if enum_ref else set()
        new_vals = [v for v in distinct_values if v not in known_values]
        if new_vals:
            reasons.append(f"新枚举值: {new_vals}")

    elif tag_type == "bitfield":
        bit_enum = tag.get("bit_enum")
        known_bits = set(merged_meta.get(bit_enum, {}).keys()) if bit_enum else set()
        all_bits = set()
        for v in distinct_values:
            if v <= 0:
                continue
            bit_pos = 0
            val = v
            while val:
                if val & 1:
                    all_bits.add(1 << bit_pos)
                val >>= 1
                bit_pos += 1
        new_bits = [b for b in all_bits if b not in known_bits]
        if new_bits:
            reasons.append(f"新 bit 位: {new_bits}")

    elif tag_type == "bool" and tag.get("bool_kind") == "undecided":
        if len(distinct_values) >= 2:
            reasons.append(f"bool_kind 未决定，存在 >=2 的值: {distinct_values}")

    return reasons


def _check_reference_integrity(tag_type, tag, merged_meta):
    """Return list of reference-integrity reason strings."""
    reasons = []

    if tag_type == "enum" and not tag.get("enum_ref"):
        reasons.append("enum_ref 未设置")
    if tag_type == "bitfield" and not tag.get("bit_enum"):
        reasons.append("bit_enum 未设置")

    if tag_type == "enum" and tag.get("enum_ref"):
        ref = tag["enum_ref"]
        if ref not in merged_meta:
            reasons.append(f"metadata key {ref} 不存在")
    if tag_type == "bitfield" and tag.get("bit_enum"):
        ref = tag["bit_enum"]
        if ref not in merged_meta:
            reasons.append(f"metadata key {ref} 不存在")

    return reasons


def _apply_validation_result(tag, reasons):
    """Set tag status/review_reason based on validation findings."""
    if reasons:
        tag["status"] = "review"
        tag["review_reason"] = "; ".join(reasons)
    else:
        if tag.get("type", "unknown") == "unknown":
            tag["status"] = "pending"
        else:
            tag["status"] = "done"
        tag.pop("review_reason", None)


def _validate_tags(tracker, conn, version_id, tags, merged_meta, tag_ids):
    """Run value validation (type violations + reference integrity) for given tag IDs."""
    if not tag_ids:
        return

    tag_values = _fetch_tag_values(conn, version_id, tag_ids)

    for tid in tag_ids:
        tag = tags[tid]
        tag_type = tag.get("type", "unknown")

        acknowledged = set(tag.get("acknowledged", []) or [])
        values = tag_values.get(tid, [])
        if acknowledged:
            values = [(v, d) for v, d in values if d not in acknowledged]

        distinct_values = sorted(set(v for v, _ in values))

        reasons = []
        reasons.extend(_check_type_violations(tag_type, tag, distinct_values, merged_meta))
        reasons.extend(_check_reference_integrity(tag_type, tag, merged_meta))
        _apply_validation_result(tag, reasons)


# ── Step 8: finalize status ─────────────────────────────────────────────────────

def _step8_finalize(tags, version_name, status_changed):
    """For tags whose status was NOT explicitly changed by any step, adjust based on type + first_seen_version."""
    for tid, tag in tags.items():
        if tid in status_changed:
            continue
        if tag.get("status") == "retired":
            continue

        tag_type = tag.get("type", "unknown")
        first_seen = tag.get("first_seen_version", version_name)

        if tag_type == "unknown":
            if first_seen == version_name:
                tag["status"] = "new"
            else:
                tag["status"] = "pending"
        else:
            tag["status"] = "done"


# ── Step 9: atomic write ────────────────────────────────────────────────────────

def _step9_write(tracker, tags, metadata, version_name, core_hash_value):
    """Write tag_registry.toml atomically (tmp + os.replace)."""
    tracker.info("Step 9: writing tag_registry.toml")

    metadata["version"] = version_name
    metadata["core_hash"] = core_hash_value

    content = _format_toml(metadata, tags)

    tmp_path = STORE_PATH + ".tmp"
    os.makedirs(os.path.dirname(STORE_PATH) or ".", exist_ok=True)
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(content)
    os.replace(tmp_path, STORE_PATH)

    tracker.info(f"Written {len(tags)} tags to {STORE_PATH}")


# ── TOML formatting ─────────────────────────────────────────────────────────────

def _format_toml(metadata, tags):
    lines = []

    # [metadata]
    lines.append("[metadata]")
    lines.append(f'version = {_format_toml_value(metadata["version"])}')
    lines.append(f'core_hash = {_format_toml_value(metadata["core_hash"])}')
    lines.append("")

    # [metadata.<key>] and [metadata.<key>.fallback]
    for key_name, _, _, _ in METADATA_KEYS:
        values = metadata.get(key_name, {})
        if values:
            lines.append(f"[metadata.{key_name}]")
            for v in sorted(values):
                lines.append(f"{v} = {_format_toml_value(values[v])}")
            lines.append("")

        fallback = metadata.get(f"{key_name}.fallback", {})
        if fallback:
            lines.append(f"[metadata.{key_name}.fallback]")
            for v in sorted(fallback):
                lines.append(f"{v} = {_format_toml_value(fallback[v])}")
            lines.append("")

    # [tags.<id>] — sorted by tag ID numerically
    for tag_id in sorted(tags, key=int):
        tag = tags[tag_id]
        lines.append(f"[tags.{tag_id}]")

        # Manual fields
        if tag.get("name"):
            lines.append(f'name = {_format_toml_value(tag["name"])}')
        lines.append(f'type = {_format_toml_value(tag.get("type", "unknown"))}')
        if "enum_ref" in tag:
            lines.append(f'enum_ref = {_format_toml_value(tag["enum_ref"])}')
        if "bit_enum" in tag:
            lines.append(f'bit_enum = {_format_toml_value(tag["bit_enum"])}')
        if "description" in tag:
            lines.append(f'description = {_format_toml_value(tag["description"])}')
        if "bool_kind" in tag:
            lines.append(f'bool_kind = {_format_toml_value(tag["bool_kind"])}')
        if "acknowledged" in tag:
            lines.append(f'acknowledged = {_format_toml_value(tag["acknowledged"])}')

        # Auto fields
        if "game_tag_name" in tag:
            lines.append(f'game_tag_name = {_format_toml_value(tag["game_tag_name"])}')
        if "aliases" in tag:
            lines.append(f'aliases = {_format_toml_value(tag["aliases"])}')
        lines.append(f'status = {_format_toml_value(tag.get("status", "new"))}')
        lines.append(f'first_seen_version = {_format_toml_value(tag["first_seen_version"])}')
        lines.append(f'card_count = {tag.get("card_count", 0)}')
        if "review_reason" in tag:
            lines.append(f'review_reason = {_format_toml_value(tag["review_reason"])}')
        if "keyword_name" in tag:
            lines.append(f'keyword_name = {_format_toml_value(tag["keyword_name"])}')
        if "keyword_text" in tag:
            lines.append(f'keyword_text = {_format_toml_value(tag["keyword_text"])}')
        if "race_id" in tag:
            lines.append(f'race_id = {tag["race_id"]}')
        lines.append("")

    return "\n".join(lines)


# ── helpers ─────────────────────────────────────────────────────────────────────

def _get_pg_conn(tracker):
    try:
        return get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "tag_registry 失败", f"PG 连接失败: {e}")
