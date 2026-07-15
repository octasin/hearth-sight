"""card_registry pipeline — scan CARD asset fields, map to DB storage, produce card_registry.toml.

See specs/pipeline/card_registry/spec.md for the full design.
"""

import os
import tomllib

import psycopg2

from src.infra.toml_format import format_toml_value as _format_toml_value
from src.infra.dbf import dbf
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry

OUTPUT_PATH = "config/card_registry.toml"

# ── Field → storage mapping ──────────────────────────────────────────────────
#
# 仅列出被抽到独立列的字段。其余字段默认落入 card_raw.data JSONB（格式为
# card_raw.data.<field_name>），无需逐一硬编码。当 card_raw 管道新增独立列
# 时，在此添加对应映射即可。

STORAGE = {
    # card_raw 独立列
    "m_ID":                "card_raw.dbf_id",
    "m_noteMiniGuid":      "card_raw.guid",
    "m_artistName":        "card_raw.artist_name",
    # card_raw locale_text 列
    "m_name":              "card_raw.name",
    "m_shortName":         "card_raw.short_name",
    "m_flavorText":        "card_raw.flavor_text",
    "m_howToGetCard":      "card_raw.how_to_get",
    # card_text 独立列
    "m_textInHand":        "card_text.raw_text",
    "m_cardTextBuilderType": "card_text.text_builder_type",
}


# ── main ────────────────────────────────────────────────────────────────────

def run():
    logger = setup_logger("card_registry")
    tracker = ErrorTracker(logger)

    # Step 1: version detection
    version_name, core_hash_value = step1_version(tracker)
    if version_name is None:
        return

    # Step 2: load existing TOML
    old_fields = step2_load_existing(tracker)

    # Step 3: read CARD asset fields
    raw_record = step3_read_card(tracker)

    # Step 4: classify fields (type + storage)
    new_fields = step4_classify(raw_record, tracker)

    # Step 5: merge
    merged = step5_merge(new_fields, old_fields)

    # Step 6: atomic write
    step6_write(tracker, merged, version_name, core_hash_value)

    tracker.summary_and_exit()


# ── Step 1: version detection ───────────────────────────────────────────────

def step1_version(tracker):
    """Check PG version table. Return (version_name, core_hash) or (None, None) if skip."""
    tracker.info("Step 1: version detection")

    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}",
                      "card_registry 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute("SELECT id, version_name, core_hash FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
    conn.close()

    if row is None:
        tracker.fatal("No version row — run version pipeline first",
                      "card_registry 失败", "version 表为空，请先运行 version 管道")

    version_id, version_name, core_hash_value = row
    tracker.info(f"Latest version: id={version_id} name={version_name} hash={core_hash_value}")

    # Check if already processed
    if os.path.exists(OUTPUT_PATH):
        try:
            with open(OUTPUT_PATH, "rb") as f:
                existing = tomllib.load(f)
            meta = existing.get("metadata", {})
            if meta.get("version") == version_name and meta.get("core_hash") == core_hash_value:
                tracker.info(f"Already processed — version {version_name} + core_hash match, skipping")
                return None, None
        except (tomllib.TOMLDecodeError, OSError):
            tracker.info("Existing card_registry.toml unreadable — reprocessing")

    return version_name, core_hash_value


# ── Step 2: load existing TOML ──────────────────────────────────────────────

def step2_load_existing(tracker):
    """Parse existing card_registry.toml, extract human-edited fields. Return {field_name: {name, aliases, description}}."""
    tracker.info("Step 2: loading existing annotations")

    if not os.path.exists(OUTPUT_PATH):
        tracker.info("No existing card_registry.toml — first run")
        return {}

    try:
        with open(OUTPUT_PATH, "rb") as f:
            data = tomllib.load(f)
    except (tomllib.TOMLDecodeError, OSError) as e:
        tracker.info(f"Cannot parse existing card_registry.toml: {e} — treating as first run")
        return {}

    old_fields = {}
    raw_fields = data.get("fields", {})
    for field_name, entry in raw_fields.items():
        preserved = {}
        name = entry.get("name")
        if name:  # only preserve non-empty names
            preserved["name"] = name
        aliases = entry.get("aliases")
        if aliases:
            preserved["aliases"] = aliases
        description = entry.get("description")
        if description:
            preserved["description"] = description
        if preserved:
            old_fields[field_name] = preserved

    tracker.info(f"Loaded {len(old_fields)} fields with human annotations")
    return old_fields


# ── Step 3: read CARD asset fields ──────────────────────────────────────────

def step3_read_card(tracker):
    """Read first CARD record. Return raw dict or fatal."""
    tracker.info("Step 3: reading CARD asset")

    records = dbf.read_records("CARD")
    if dbf.is_error(records):
        tracker.fatal(f"CARD asset missing: {dbf.error_message(records)}",
                      "card_registry 失败", f"CARD asset 读取失败: {dbf.error_message(records)}")

    if not records:
        tracker.fatal("CARD asset has zero records",
                      "card_registry 失败", "CARD asset 无记录")

    first = records[0]
    tracker.info(f"CARD first record: {len(first)} fields")
    return first


# ── Step 4: classify fields ─────────────────────────────────────────────────

def step4_classify(raw_record, tracker):
    """For each field in raw_record, determine type and storage.

    Storage: explicit mapping in STORAGE takes priority, otherwise defaults to
    card_raw.data.<field_name> (the JSONB column).
    """
    tracker.info("Step 4: classifying fields")

    fields = {}
    for key, val in raw_record.items():
        field_type = _classify_type(key, val)
        storage = STORAGE.get(key, f"card_raw.data.{key}")
        fields[key] = {"type": field_type, "storage": storage}

    tracker.info(f"Classified {len(fields)} fields")
    return fields


def _classify_type(key, val):
    """Determine field type from value and naming convention."""
    if isinstance(val, dict) and "m_locValues" in val:
        return "locale_string"
    if key.endswith("Event") and isinstance(val, int):
        return "string"  # Converted to event name in card_raw pipe
    if isinstance(val, int):
        return "number"
    if isinstance(val, str):
        return "string"
    return "string"


# ── Step 5: merge ───────────────────────────────────────────────────────────

def step5_merge(new_fields, old_fields):
    """Merge pipeline fields (type/storage) with human fields (name/aliases/description).

    - type/storage: always overwritten from pipeline
    - name: new fields get ""; existing non-empty names preserved
    - aliases/description: preserved if old TOML had non-empty value; otherwise key missing
    - Fields in old_fields but not in new_fields: preserved unchanged
    """
    merged = {}

    # Start with old-only fields (gone from CARD but preserved)
    for field_name, old_entry in old_fields.items():
        if field_name not in new_fields:
            merged[field_name] = dict(old_entry)

    # Merge CARD fields
    for field_name, new_entry in new_fields.items():
        entry = {"type": new_entry["type"], "storage": new_entry["storage"]}

        old_entry = old_fields.get(field_name, {})

        # name: preserve non-empty old value, else ""
        old_name = old_entry.get("name", "")
        entry["name"] = old_name if old_name else ""

        # aliases: preserve non-empty old value
        old_aliases = old_entry.get("aliases")
        if old_aliases:
            entry["aliases"] = old_aliases

        # description: preserve non-empty old value
        old_description = old_entry.get("description")
        if old_description:
            entry["description"] = old_description

        merged[field_name] = entry

    return merged


# ── Step 6: atomic write ────────────────────────────────────────────────────

def step6_write(tracker, fields, version_name, core_hash_value):
    """Write card_registry.toml atomically (tmp + os.replace)."""
    tracker.info("Step 6: writing card_registry.toml")

    content = format_toml(fields, version_name, core_hash_value)

    tmp_path = OUTPUT_PATH + ".tmp"
    os.makedirs(os.path.dirname(OUTPUT_PATH) or ".", exist_ok=True)
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(content)
    os.replace(tmp_path, OUTPUT_PATH)

    tracker.info(f"Written {len(fields)} fields to {OUTPUT_PATH}")


# ── TOML formatting ─────────────────────────────────────────────────────────

def format_toml(fields, version_name, core_hash_value):
    lines = []

    # [metadata]
    lines.append("[metadata]")
    lines.append(f'version = {_format_toml_value(version_name)}')
    lines.append(f'core_hash = {_format_toml_value(core_hash_value)}')
    lines.append("")

    # [fields.<name>] — sorted alphabetically
    for field_name in sorted(fields):
        entry = fields[field_name]
        lines.append(f"[fields.{field_name}]")

        # Pipeline fields
        lines.append(f'type = {_format_toml_value(entry["type"])}')
        lines.append(f'storage = {_format_toml_value(entry["storage"])}')

        # Human fields
        lines.append(f'name = {_format_toml_value(entry.get("name", ""))}')
        if "aliases" in entry:
            lines.append(f'aliases = {_format_toml_value(entry["aliases"])}')
        if "description" in entry:
            lines.append(f'description = {_format_toml_value(entry["description"])}')

        lines.append("")

    return "\n".join(lines)
