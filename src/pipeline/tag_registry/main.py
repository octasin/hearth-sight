"""tag_registry pipeline — auto-discover tags, infer metadata, validate annotations.

5-step pipeline. See specs/pipeline/tag_registry/spec.md for the full design.
"""

from pathlib import Path
import tomli_w
import tomllib

import psycopg2

from src.infra.game_strings import game_strings
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry
from src.infra.registry_guard import HumanFieldLoss, assert_human_fields_preserved
from src.infra.version_check import get_current_version, toml_is_fresh

STORE_PATH = "config/tag_registry.toml"


# ── main ────────────────────────────────────────────────────────────────────────

def run():
    logger = setup_logger("tag_registry")
    tracker = ErrorTracker(logger)

    # Step 1: version detection
    version_id, version_name, core_hash_value = step1_version(tracker)
    if version_id is None:
        return

    # Step 2: load existing annotations
    old_tags, old_metadata = step2_load_existing(tracker)

    # Step 3: GAME_TAG → tag skeleton
    tags, seen_in_game_tag, status_changed = step3_game_tag(tracker, old_tags, version_name)

    # Step 4: metadata registration (s_*Names → enum_class)
    metadata = step4_metadata_registry(tracker, old_metadata)

    # Step 5: CARD_TAG layer
    conn = _get_pg_conn(tracker)
    seen_in_card_tag, sc5 = step5_card_tag(
        tracker, conn, version_id, tags, old_metadata,
        version_name, seen_in_game_tag,
    )
    status_changed |= sc5
    conn.close()

    # Step 6: finalize status for tags whose status wasn't explicitly changed
    step6_finalize(tags, version_name, status_changed)

    # Step 7: atomic write
    step7_write(tracker, tags, metadata, version_name, core_hash_value)

    tracker.summary_and_exit()


# ── Step 1: version detection ───────────────────────────────────────────────────

def step1_version(tracker):
    """Compute version from game files, check TOML freshness. Return (version_id, version_name, core_hash) or (None, None, None) if skip."""
    tracker.info("Step 1: version detection")

    version_name, core_hash_value = get_current_version(tracker)

    if toml_is_fresh(STORE_PATH, version_name, core_hash_value):
        tracker.info("Already processed — skipping")
        return None, None, None

    # Look up version_id from PG (needed for card_tag queries)
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "tag_registry 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute(
            "SELECT id FROM version WHERE version_name = %s AND core_hash = %s ORDER BY id DESC LIMIT 1",
            (version_name, core_hash_value),
        )
        row = cur.fetchone()
    conn.close()

    if row is None:
        tracker.fatal("No version row — run version pipeline first",
                      "tag_registry 失败", "version 表为空，请先运行 version 管道")

    version_id = row[0]
    tracker.info(f"PG version_id = {version_id}")
    return version_id, version_name, core_hash_value


# ── Step 2: load existing annotations ───────────────────────────────────────────

def step2_load_existing(tracker):
    """Parse existing tag_registry.toml, preprocess defaults. Return (tags, metadata)."""
    tracker.info("Step 2: loading existing annotations")

    tags = {}
    metadata = {}

    if not Path(STORE_PATH).exists():
        tracker.info("No existing tag_registry.toml — first run")
        return tags, metadata

    try:
        with open(STORE_PATH, "rb") as f:
            data = tomllib.load(f)
    except OSError as e:
        tracker.info(f"Cannot read existing tag_registry.toml: {e} — treating as first run")
        return tags, metadata
    except tomllib.TOMLDecodeError as e:
        tracker.fatal(
            f"tag_registry.toml 解析失败: {e}",
            "tag_registry 失败",
            f"现有 tag_registry.toml 包含语法错误，无法解析。请手动修复文件后重试。错误: {e}",
        )

    # Parse tags
    raw_tags = data.get("tags", {})
    for key, tag in raw_tags.items():
        tid = int(key)
        normalized = dict(tag)
        if "type" not in normalized or normalized["type"] is None:
            normalized["type"] = "unknown"
        if "name" not in normalized or normalized["name"] is None:
            normalized["name"] = ""
        tags[tid] = normalized

    # Parse metadata: version, core_hash, and s_*Names registry
    raw_meta = data.get("metadata", {})
    metadata["version"] = raw_meta.get("version", "")
    metadata["core_hash"] = raw_meta.get("core_hash", "")
    # Copy s_*Names = ENUM_CLASS entries (everything not version/core_hash)
    for k, v in raw_meta.items():
        if k not in ("version", "core_hash"):
            metadata[k] = v

    tracker.info(f"Loaded {len(tags)} tags, metadata registry: {len(metadata) - 2} entries")
    return tags, metadata


# ── Step 3: GAME_TAG → tag skeleton ─────────────────────────────────────────────


def step3_game_tag(tracker, old_tags, version_name):
    """Extract GAME_TAG enum, build tag skeletons. Return (tags, seen_set, status_changed_set)."""
    tracker.info("Step 3: GAME_TAG → tag skeleton")

    from src.infra.enum_extractor import enum_extractor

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
                "aliases": [],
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

    tracker.info(f"GAME_TAG: {len(result)} enum entries, {len(tags)} total tags")
    return tags, seen_in_game_tag, status_changed




# ── Step 4: metadata registration ───────────────────────────────────────────────

def step4_metadata_registry(tracker, old_metadata):
    """Write s_*Names → enum_class registry into [metadata] section.

    Reads discover_maps() from GameStrings.cs, keeps version/core_hash from old.
    """
    tracker.info("Step 4: metadata registration")

    maps = game_strings.discover_maps()
    if game_strings.is_error(maps):
        tracker.fatal(f"discover_maps() failed: {game_strings.error_message(maps)}",
                      "tag_registry 失败", f"GameStrings.cs 扫描失败: {game_strings.error_message(maps)}")

    metadata = {}
    metadata["version"] = old_metadata.get("version", "")
    metadata["core_hash"] = old_metadata.get("core_hash", "")
    for variant, enum_class in sorted(maps.items()):
        metadata[variant] = enum_class

    tracker.info(f"Registered {len(maps)} s_*Names → enum_class entries")
    return metadata


# ── Step 5: CARD_TAG layer ──────────────────────────────────────────────────────

def step5a_card_count(conn, version_id, tags, version_name, tracker):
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


def step5b_tag_inclusion(tags, card_counts):
    """Re-activate retired tags that reappear in card_tag data."""
    seen_in_card_tag = set(card_counts.keys())
    status_changed = set()
    for tid in seen_in_card_tag:
        if tid not in tags:
            continue
        tag = tags[tid]
        if tag.get("status") == "retired":
            tag["status"] = "review"
            tag["review_reason"] = "已退役 tag 重新出现"
            status_changed.add(tid)
    return seen_in_card_tag, status_changed


def step5c_validation_targets(tags):
    """Determine which tags need value validation.

    Returns tags_to_validate set + status_changed.
    """
    tags_to_validate = set()
    status_changed = set()

    for tid, tag in tags.items():
        status = tag.get("status", "new")
        tag_type = tag.get("type", "unknown")

        if status == "retired":
            continue
        if tag_type == "ignored":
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

    return tags_to_validate, status_changed


def step5e_retirement(tags, seen_in_game_tag, seen_in_card_tag):
    """Retire tags not seen in any data source."""
    all_seen = seen_in_game_tag | seen_in_card_tag
    status_changed = set()
    for tid, tag in tags.items():
        if tid not in all_seen:
            tag["status"] = "retired"
            tag["card_count"] = 0
            tag.pop("review_reason", None)
            status_changed.add(tid)
    return status_changed


def step5_card_tag(tracker, conn, version_id, tags, old_metadata, version_name,
                    seen_in_game_tag):
    """card_count + inclusion + manual change detection + value validation + retirement.
    Returns (seen_in_card_tag, status_changed_set)."""
    status_changed = set()

    # 5a: card_count
    tracker.info("Step 5a: card_count")
    card_counts, changed = step5a_card_count(conn, version_id, tags, version_name, tracker)
    status_changed |= changed

    # 5b: tag inclusion
    tracker.info("Step 5b: tag inclusion")
    seen_in_card_tag, changed = step5b_tag_inclusion(tags, card_counts)
    status_changed |= changed

    # 5c/5d: validation targets + value validation
    tracker.info("Step 5c/5d: manual change detection + value validation")
    tags_to_validate, changed = step5c_validation_targets(tags)
    status_changed |= changed

    if tags_to_validate:
        _validate_tags(tracker, conn, version_id, tags, old_metadata, tags_to_validate)
        status_changed |= tags_to_validate

    # 5e: retirement
    tracker.info("Step 5e: retirement")
    changed = step5e_retirement(tags, seen_in_game_tag, seen_in_card_tag)
    status_changed |= changed

    tracker.info(f"5a: {len(card_counts)} tags with card_count")
    tracker.info(f"5b: {len(seen_in_card_tag)} tags in card_tag")
    tracker.info(f"5d: {len(tags_to_validate)} tags validated")
    tracker.info(f"5e: retired {sum(1 for t in tags.values() if t.get('status') == 'retired')} tags")

    return seen_in_card_tag, status_changed


# ── Value validation helpers ────────────────────────────────────────────────────

def _get_known_values(conn, old_metadata, tag, tag_type):
    """Query tag_enum for known values of a given enum_ref or bit_enum.

    Returns set of known integer values, or None if the reference can't be resolved.
    """
    if tag_type == "enum":
        ref = tag.get("enum_ref")
    elif tag_type == "bitfield":
        ref = tag.get("bit_enum")
    else:
        return None

    if not ref:
        return None

    # ref is a variant name like "s_classNames"
    enum_class = old_metadata.get(ref)
    if not enum_class:
        return None

    with conn.cursor() as cur:
        cur.execute(
            "SELECT value FROM tag_enum WHERE enum_class = %s AND variant = %s",
            (enum_class, ref),
        )
        return {row[0] for row in cur.fetchall()}


def _fetch_tag_values(conn, version_id, tag_ids):
    """Fetch (tag_value, dbf_id) from card_tag, grouped by tag_id."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT tag_id, origin_value, dbf_id FROM card_tag "
            "WHERE version_id = %s AND tag_id = ANY(%s)",
            (version_id, list(tag_ids)),
        )
        rows = cur.fetchall()
    tag_values = {}
    for tid, val, dbf_id in rows:
        tag_values.setdefault(tid, []).append((val, dbf_id))
    return tag_values


def _check_type_violations(tag_type, tag, distinct_values, conn, old_metadata):
    """Return list of type-violation reason strings for a single tag."""
    reasons = []

    if tag_type == "enum":
        known_values = _get_known_values(conn, old_metadata, tag, "enum")
        if known_values is not None:
            new_vals = [v for v in distinct_values if v not in known_values]
            if new_vals:
                reasons.append(f"新枚举值: {new_vals}")
        else:
            reasons.append("enum_ref 无法解析（tag_enum 中无对应 variant）")

    elif tag_type == "bitfield":
        known_bits = _get_known_values(conn, old_metadata, tag, "bitfield")
        if known_bits is not None:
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
        else:
            reasons.append("bit_enum 无法解析（tag_enum 中无对应 variant）")

    elif tag_type == "bool" and tag.get("bool_kind") == "undecided":
        if len(distinct_values) >= 2:
            reasons.append(f"bool_kind 未决定，存在 >=2 的值: {distinct_values}")

    return reasons


def _check_reference_integrity(tag_type, tag):
    """Return list of reference-integrity reason strings."""
    reasons = []

    if tag_type == "enum" and not tag.get("enum_ref"):
        reasons.append("enum_ref 未设置")
    if tag_type == "bitfield" and not tag.get("bit_enum"):
        reasons.append("bit_enum 未设置")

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


def _validate_tags(tracker, conn, version_id, tags, old_metadata, tag_ids):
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
        reasons.extend(_check_type_violations(tag_type, tag, distinct_values, conn, old_metadata))
        reasons.extend(_check_reference_integrity(tag_type, tag))
        _apply_validation_result(tag, reasons)


# ── Step 6: finalize status ─────────────────────────────────────────────────────

def step6_finalize(tags, version_name, status_changed):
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
        elif tag_type == "ignored":
            tag["status"] = "done"
            tag.pop("review_reason", None)
        else:
            tag["status"] = "done"


# ── Step 7: atomic write ───────────────────────────────────────────────────────

def step7_write(tracker, tags, metadata, version_name, core_hash_value):
    """Write tag_registry.toml atomically (tmp + os.replace)."""
    tracker.info("Step 7: writing tag_registry.toml")

    metadata["version"] = version_name
    metadata["core_hash"] = core_hash_value

    # Build ordered output dict for tomli_w
    tags_out: dict[str, dict[str, object]] = {}
    for tag_id in sorted(tags, key=int):
        tag = tags[tag_id]
        entry: dict[str, object] = {}

        # Manual fields
        name = tag.get("name")
        if name:
            entry["name"] = name
        entry["type"] = tag.get("type", "unknown")
        for f in ("enum_ref", "bit_enum", "description", "bool_kind",
                  "acknowledged", "game_tag_name", "aliases", "review_reason"):
            val = tag.get(f)
            if val is not None:
                entry[f] = val

        # Required auto fields
        entry["status"] = tag.get("status", "new")
        entry["first_seen_version"] = tag["first_seen_version"]
        entry["card_count"] = tag.get("card_count", 0)

        tags_out[str(tag_id)] = entry

    # metadata section with sorted enum keys
    meta_out: dict[str, object] = {"version": metadata["version"], "core_hash": metadata["core_hash"]}
    for key, value in sorted(metadata.items()):
        if key not in ("version", "core_hash"):
            meta_out[key] = value

    data: dict[str, object] = {"metadata": meta_out, "tags": tags_out}

    store = Path(STORE_PATH)
    old_path = store.with_suffix(".old.toml")
    tmp_path = store.with_suffix(".tmp")
    store.parent.mkdir(parents=True, exist_ok=True)

    # W3 ② 写入读回校验：活文件基线 → 写 tmp → 解析回读 → 人工字段保全过了才动活文件。
    # review_reason 不入守卫：管线有合法转移（退役 tag 复现时写/状态回落时清）。
    baseline: dict = {}
    if store.exists():
        try:
            with open(store, "rb") as f:
                baseline = tomllib.load(f).get("tags", {})
        except (OSError, tomllib.TOMLDecodeError):
            baseline = {}
    with open(tmp_path, "wb") as f:
        tomli_w.dump(data, f)
    with open(tmp_path, "rb") as f:
        parsed = tomllib.load(f)
    try:
        assert_human_fields_preserved(
            baseline, parsed.get("tags", {}),
            ["name", "aliases", "description", "enum_ref", "bit_enum",
             "bool_kind", "acknowledged"], "tag_registry")
    except HumanFieldLoss as e:
        tmp_path.unlink(missing_ok=True)
        tracker.fatal(
            f"写入读回校验失败，放弃写入（活文件未动）: {e}",
            "tag_registry 失败",
            f"人工字段保全断言失败，本次不写入: {e}",
        )

    if store.exists():
        try:
            store.replace(old_path)
        except OSError as e:
            tracker.warn(f"Failed to backup old tag_registry.toml: {e}")
    tmp_path.replace(store)

    tracker.info(f"Written {len(tags)} tags to {STORE_PATH}")


# ── helpers ─────────────────────────────────────────────────────────────────────

def _get_pg_conn(tracker):
    try:
        return get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "tag_registry 失败", f"PG 连接失败: {e}")
