"""card_asset_registry pipeline — scan CARD asset fields, determine types, produce card_asset_registry.toml.

Field name lowercased = card_asset_data column name. No storage mapping needed.

See specs/pipeline/card_asset_registry/spec.md for the full design.
"""

from pathlib import Path
import tomli_w
import tomllib

from src.infra.dbf import dbf
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.registry_guard import HumanFieldLoss, assert_human_fields_preserved
from src.infra.version_check import get_current_version, toml_is_fresh

OUTPUT_PATH = "config/card_asset_registry.toml"


# ── main ────────────────────────────────────────────────────────────────────

def run():
    logger = setup_logger("card_asset_registry")
    tracker = ErrorTracker(logger)

    # Step 1: version detection
    version_name, core_hash_value = step1_version(tracker)
    if version_name is None:
        return

    # Step 2: load existing TOML
    old_fields = step2_load_existing(tracker)

    # Step 3: read CARD asset fields
    raw_record = step3_read_card(tracker)

    # Step 4: classify fields (type only)
    new_fields = step4_classify(raw_record, tracker)

    # Step 5: merge
    merged = step5_merge(new_fields, old_fields)

    # Step 6: atomic write
    step6_write(tracker, merged, version_name, core_hash_value)

    tracker.summary_and_exit()


# ── Step 1: version detection ───────────────────────────────────────────────

def step1_version(tracker):
    """Compute version from game files, check TOML freshness. Returns (version_name, core_hash) or (None, None) if skip."""
    tracker.info("Step 1: version detection")

    version_name, core_hash_value = get_current_version(tracker)

    if toml_is_fresh(OUTPUT_PATH, version_name, core_hash_value):
        tracker.info("Already processed — skipping")
        return None, None

    return version_name, core_hash_value


# ── Step 2: load existing TOML ──────────────────────────────────────────────

def step2_load_existing(tracker):
    """Parse existing card_asset_registry.toml, extract human-edited fields. Return {field_name: {name, aliases, description}}."""
    tracker.info("Step 2: loading existing annotations")

    if not Path(OUTPUT_PATH).exists():
        tracker.info("No existing card_asset_registry.toml — first run")
        return {}

    try:
        with open(OUTPUT_PATH, "rb") as f:
            data = tomllib.load(f)
    except OSError as e:
        tracker.info(f"Cannot read existing card_asset_registry.toml: {e} — treating as first run")
        return {}
    except tomllib.TOMLDecodeError as e:
        tracker.fatal(
            f"card_asset_registry.toml 解析失败: {e}",
            "card_asset_registry 失败",
            f"现有 card_asset_registry.toml 包含语法错误，无法解析。请手动修复文件后重试。错误: {e}",
        )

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
        # Preserve type for manually-added fields (not discovered from CARD asset)
        field_type = entry.get("type")
        if field_type:
            preserved["type"] = field_type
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
                      "card_asset_registry 失败", f"CARD asset 读取失败: {dbf.error_message(records)}")

    if not records:
        tracker.fatal("CARD asset has zero records",
                      "card_asset_registry 失败", "CARD asset 无记录")

    first = records[0]
    tracker.info(f"CARD first record: {len(first)} fields")
    return first


# ── Step 4: classify fields ─────────────────────────────────────────────────

def step4_classify(raw_record, tracker):
    """For each field in raw_record, determine type.

    Field name lowercased = card_asset_data column name — no storage field needed.
    """
    tracker.info("Step 4: classifying fields")

    fields = {}
    for key, val in raw_record.items():
        field_type = _classify_type(key, val)
        fields[key] = {"type": field_type}

    tracker.info(f"Classified {len(fields)} fields")
    return fields


def _classify_type(key, val):
    """Determine field type from value and naming convention."""
    if isinstance(val, dict) and "m_locValues" in val:
        return "locale_string"
    if key.endswith("Event") and isinstance(val, int):
        return "string"  # Event field — stored as int in dbf
    if isinstance(val, int):
        return "number"
    if isinstance(val, str):
        return "string"
    return "string"


# ── Step 5: merge ───────────────────────────────────────────────────────────

def step5_merge(new_fields, old_fields):
    """Merge pipeline fields (type) with human fields (name/aliases/description).

    - type: always overwritten from pipeline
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
        entry = {"type": new_entry["type"]}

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
    """Write card_asset_registry.toml atomically (tmp + os.replace)."""
    tracker.info("Step 6: writing card_asset_registry.toml")

    fields_out: dict[str, dict[str, object]] = {}
    for order, (field_name, entry) in enumerate(fields.items()):
        f: dict[str, object] = {}
        f["order"] = order
        f["type"] = entry["type"]
        f["name"] = entry.get("name", "")
        if "aliases" in entry:
            f["aliases"] = entry["aliases"]
        if "description" in entry:
            f["description"] = entry["description"]
        fields_out[field_name] = f

    data: dict[str, object] = {
        "metadata": {"version": version_name, "core_hash": core_hash_value},
        "fields": fields_out,
    }

    store = Path(OUTPUT_PATH)
    old_path = store.with_suffix(".old.toml")
    tmp_path = store.with_suffix(".tmp")
    store.parent.mkdir(parents=True, exist_ok=True)

    # W3 ② 写入读回校验：活文件基线 → 写 tmp → 解析回读 → 人工字段保全过了才动活文件
    baseline: dict = {}
    if store.exists():
        try:
            with open(store, "rb") as f:
                baseline = tomllib.load(f).get("fields", {})
        except (OSError, tomllib.TOMLDecodeError):
            baseline = {}
    with open(tmp_path, "wb") as f:
        tomli_w.dump(data, f)
    with open(tmp_path, "rb") as f:
        parsed = tomllib.load(f)
    try:
        assert_human_fields_preserved(
            baseline, parsed.get("fields", {}),
            ["name", "aliases", "description"], "card_asset_registry")
    except HumanFieldLoss as e:
        tmp_path.unlink(missing_ok=True)
        tracker.fatal(
            f"写入读回校验失败，放弃写入（活文件未动）: {e}",
            "card_asset_registry 失败",
            f"人工字段保全断言失败，本次不写入: {e}",
        )

    if store.exists():
        try:
            store.replace(old_path)
        except OSError as e:
            tracker.warn(f"Failed to backup old card_asset_registry.toml: {e}")
    tmp_path.replace(store)

    tracker.info(f"Written {len(fields)} fields to {OUTPUT_PATH}")
