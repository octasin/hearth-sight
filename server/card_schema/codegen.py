"""card_schema codegen — generate card_field VIEW SQL from TOML configs.

Pure function: generate_view_sql(schema, lock, card_registry) -> str.
No file I/O.
"""

from __future__ import annotations


# ── public API ────────────────────────────────────────────────────────────────


def generate_view_sql(schema: dict, lock: dict, card_registry: dict) -> str:
    """Return SELECT column expressions (no outer DDL / FROM clause)."""
    _validate(schema, lock, card_registry)
    lines = []
    for col_name, field in schema["fields"].items():
        expr = _build_field(col_name, field, schema, lock, card_registry)
        lines.append(f"  {expr} AS {col_name}")
    return ",\n".join(lines)


# ── field-level dispatch ─────────────────────────────────────────────────────


def _build_field(col_name: str, field: dict, schema: dict,
                 lock: dict, card_registry: dict) -> str:
    """Route one field to the correct generator."""
    has_source = "source" in field
    has_sources = "sources" in field
    has_special = "special" in field
    guard = field.get("guard")

    body = None
    if has_special:
        body = _build_special(field["special"], lock)
    elif has_sources:
        ftype = field["type"]
        if ftype == "boolean":
            body = _build_check(field["sources"], lock, card_registry)
        elif ftype in ("enum_set", "label_set"):
            body = _build_fill(field["sources"], ftype, lock, card_registry)
        else:
            raise ValueError(
                f"Field '{col_name}': type '{ftype}' does not support 'sources'"
            )
    elif has_source:
        body = _build_direct(field["source"], field["type"], lock, card_registry)
    else:
        raise ValueError(f"Field '{col_name}': missing source, sources, or special")

    if guard:
        guard_expr = _build_check(guard, lock, card_registry)
        body = f"CASE WHEN ({guard_expr}) THEN ({body}) ELSE NULL END"

    return body


# ── validation ───────────────────────────────────────────────────────────────


def _validate(schema: dict, lock: dict, card_registry: dict) -> None:
    lock_tag_ids = lock.get("tag", {}).get("id", {})

    for col_name, field in schema["fields"].items():
        ftype = field["type"]
        has_source = "source" in field
        has_sources = "sources" in field
        has_special = "special" in field

        # mutual exclusivity
        count = sum([has_source, has_sources, has_special])
        if count == 0:
            raise ValueError(
                f"Field '{col_name}': missing source, sources, or special"
            )
        if count > 1:
            raise ValueError(
                f"Field '{col_name}': source/sources/special are mutually exclusive"
            )

        # type × special match
        if has_special:
            _validate_special_type(col_name, ftype, field["special"])

        # collect all tag references — must exist in lock
        tag_refs = []
        if has_source:
            _collect_tag_refs(field["source"], tag_refs)
        if has_sources:
            for group in field["sources"]:
                for entry in group:
                    _collect_tag_refs(entry, tag_refs)
        if "guard" in field:
            for group in field["guard"]:
                for entry in group:
                    _collect_tag_refs(entry, tag_refs)

        for tag_id in tag_refs:
            tid_str = str(tag_id)
            if tid_str not in lock_tag_ids:
                raise ValueError(
                    f"Field '{col_name}': tag {tag_id} not in lock [tag.id]"
                )


def _collect_tag_refs(entry: dict, out: list) -> None:
    if entry.get("source") == "tag":
        out.append(entry["id"])
    if "via" in entry:
        for hop in entry["via"]:
            out.append(hop["tag"])


_SPECIAL_TYPES = {
    "keyword": "enum_set",
    "ref_keyword": "enum_set",
    "race": "enum_set",
    "class": "enum_set",
    "set": "id",
    "standard": "boolean",
    "wild": "boolean",
}


def _validate_special_type(col_name: str, ftype: str, special: str) -> None:
    expected = _SPECIAL_TYPES.get(special)
    if expected is None:
        raise ValueError(
            f"Field '{col_name}': unknown special '{special}'"
        )
    if ftype != expected:
        raise ValueError(
            f"Field '{col_name}': special '{special}' requires type '{expected}', "
            f"got '{ftype}'"
        )


# ── direct — source 单数 ─────────────────────────────────────────────────────


def _build_direct(source: dict, ftype: str,
                  lock: dict, card_registry: dict) -> str:
    src = source["source"]

    if src == "tag":
        return _direct_tag(source, ftype, lock)
    elif src == "card_data":
        return _direct_card_data(source, ftype, card_registry)
    else:
        raise ValueError(f"Unknown source type: {src}")


def _direct_tag(source: dict, ftype: str, lock: dict) -> str:
    tag_id = source["id"]
    tag_info = _get_tag_info(str(tag_id), lock)
    tag_type = tag_info["type"]

    # via hops
    via = source.get("via", [])
    if via:
        return _via_tag(source, ftype, tag_type, lock)

    sub = _tag_value_subquery(tag_id)

    if ftype == "number":
        if tag_type != "number":
            raise ValueError(f"tag {tag_id}: type '{tag_type}' cannot feed number field")
        if "default" in source:
            return f"COALESCE({sub}, {source['default']})"
        return sub

    elif ftype == "boolean":
        if tag_type != "boolean":
            raise ValueError(f"tag {tag_id}: type '{tag_type}' cannot feed boolean field")
        bool_op = tag_info["bool_kind"]
        op = "= 1" if bool_op == "eq1" else ">= 1"
        return f"COALESCE({sub} {op}, FALSE)"

    elif ftype == "enum":
        if tag_type not in ("enum", "number"):
            raise ValueError(f"tag {tag_id}: type '{tag_type}' cannot feed enum field")
        return sub

    else:
        raise ValueError(f"Direct tag source does not support field type '{ftype}'")


def _direct_card_data(source: dict, ftype: str, card_registry: dict) -> str:
    path = source["id"]
    # path format: "card_raw.<col>" or "card_raw.data.<key>"
    table, rest = path.split(".", 1)
    if table == "card_raw" and rest.startswith("data."):
        key = rest[5:]  # after "data."
        return f"cr.data ->> '{key}'"
    elif table == "card_raw":
        return f"cr.{rest}"
    elif table == "card_text":
        return f"ctext.{rest}"
    else:
        raise ValueError(f"Unknown card_data table: {table}")


# ── check — boolean sources (OR of AND groups) ───────────────────────────────


def _build_check(sources: list, lock: dict, card_registry: dict) -> str:
    clauses = []
    for group in sources:
        parts = []
        for entry in group:
            parts.append(_check_entry(entry, lock, card_registry))
        if len(parts) == 1:
            clauses.append(parts[0])
        else:
            clauses.append("(" + " AND ".join(parts) + ")")
    body = " OR ".join(clauses)
    if len(clauses) > 1:
        body = f"({body})"
    return body


def _check_entry(entry: dict, lock: dict, card_registry: dict) -> str:
    src = entry["source"]
    if src == "tag":
        return _check_tag_entry(entry, lock)
    elif src == "card_data":
        return _check_card_data_entry(entry, card_registry)
    else:
        raise ValueError(f"Unknown check source: {src}")


def _check_tag_entry(entry: dict, lock: dict) -> str:
    tag_id = entry["id"]
    tag_info = _get_tag_info(str(tag_id), lock)
    tag_type = tag_info["type"]
    via = entry.get("via", [])

    condition = _tag_condition(tag_type, entry, lock)
    if via:
        return _via_check_entry(tag_id, entry, tag_type, condition, lock)

    not_prefix = "NOT " if entry.get("not") else ""
    return (
        f"{not_prefix}EXISTS(SELECT 1 FROM card_tag ct "
        f"WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id} "
        f"AND {condition})"
    )


def _tag_condition(tag_type: str, entry: dict, lock: dict) -> str:
    if tag_type == "boolean":
        bool_kind = _get_tag_info(str(entry["id"]), lock).get("bool_kind", "ge1")
        return f"ct.tag_value {'= 1' if bool_kind == 'eq1' else '>= 1'}"
    elif tag_type == "number":
        return _number_condition(entry)
    elif tag_type == "enum":
        if "in" in entry:
            values = entry["in"]
            # values are strings (enum names) — for now pass through as-is
            # the caller should have resolved them to ints from lock
            vals_str = ", ".join(str(_resolve_enum_value(v, entry, lock)) for v in values)
            return f"ct.tag_value IN ({vals_str})"
        else:
            raise ValueError(f"enum tag {entry['id']}: check requires 'in'")
    elif tag_type == "bitfield":
        if "in" in entry:
            values = entry["in"]
            total_mask = sum(_bit_mask(v, entry, lock) for v in values)
            return f"(ct.tag_value & {total_mask}) > 0"
        else:
            raise ValueError(f"bitfield tag {entry['id']}: check requires 'in'")
    else:
        raise ValueError(f"tag {entry['id']}: unsupported tag_type '{tag_type}' for check")


def _number_condition(entry: dict) -> str:
    parts = []
    if "ge" in entry:
        parts.append(f"ct.tag_value >= {entry['ge']}")
    if "le" in entry:
        parts.append(f"ct.tag_value <= {entry['le']}")
    if "in" in entry:
        vals = ", ".join(str(v) for v in entry["in"])
        parts.append(f"ct.tag_value IN ({vals})")
    return " AND ".join(parts) if parts else "TRUE"


def _resolve_enum_value(name: str, entry: dict, lock: dict) -> int:
    """Resolve enum name to integer value.  For tests that pass integers
    directly, just return as-is."""
    try:
        return int(name)
    except (ValueError, TypeError):
        pass
    # Look up in lock — tag.enum_ref maps to enum class, then we'd need
    # the actual values from tag_enum.  Not available at codegen time,
    # so we rely on the lock/TOML author to provide integer values.
    raise ValueError(
        f"Enum value '{name}' for tag {entry['id']} could not be resolved "
        f"to an integer.  Provide integer values in the 'in' list."
    )


def _bit_mask(name: str, entry: dict, lock: dict) -> int:
    """Convert enum value to bit mask.  For bitfield, the value is the enum
    integer, and bit_position = value - 1."""
    val = _resolve_enum_value(name, entry, lock)
    return 1 << (val - 1)


def _check_card_data_entry(entry: dict, card_registry: dict) -> str:
    path = entry["path"]
    table, rest = path.split(".", 1)
    if table == "card_raw":
        col = rest if not rest.startswith("data.") else None
        if col:
            ref = f"cr.{col}"
        else:
            key = rest[5:]
            ref = f"(cr.data ->> '{key}')::int"
    else:
        ref = f"cr.{rest}"

    not_prefix = "NOT " if entry.get("not") else ""
    if "ge" in entry and "le" in entry:
        return f"{not_prefix}({ref} >= {entry['ge']} AND {ref} <= {entry['le']})"
    elif "ge" in entry:
        return f"{not_prefix}({ref} >= {entry['ge']})"
    elif "le" in entry:
        return f"{not_prefix}({ref} <= {entry['le']})"
    elif "in" in entry:
        if table == "card_raw":
            vals = ", ".join(f"'{v}'" for v in entry["in"])
            return f"{not_prefix}({ref} IN ({vals}))"
        else:
            vals = ", ".join(str(v) for v in entry["in"])
            return f"{not_prefix}({ref} IN ({vals}))"
    return "TRUE"


# ── fill — multi-value sources (UNION → ARRAY) ───────────────────────────────


def _build_fill(sources: list, ftype: str, lock: dict,
                card_registry: dict) -> str:
    branches = []
    for group in sources:
        for entry in group:
            branch = _fill_entry(entry, ftype, lock, card_registry)
            if branch:
                branches.append(branch)

    if not branches:
        return "ARRAY[]::int[]" if ftype == "enum_set" else "ARRAY[]::text[]"

    union_body = " UNION ".join(branches)
    return f"ARRAY(SELECT DISTINCT v FROM ({union_body}) _fill)"


def _fill_entry(entry: dict, ftype: str, lock: dict, card_registry: dict) -> str | None:
    src = entry["source"]
    if src != "tag":
        return None  # card_data fill not implemented yet

    tag_id = entry["id"]
    tag_info = _get_tag_info(str(tag_id), lock)
    tag_type = tag_info["type"]

    if ftype == "label_set":
        return _fill_label(entry, tag_type, lock)
    elif ftype == "enum_set":
        return _fill_enum(entry, tag_type, lock)
    return None


def _fill_label(entry: dict, tag_type: str, lock: dict) -> str:
    tag_id = entry["id"]
    label = entry.get("name") or f"tag{tag_id}"
    condition = "TRUE"
    if tag_type == "boolean":
        bool_kind = _get_tag_info(str(tag_id), lock).get("bool_kind", "ge1")
        op = "= 1" if bool_kind == "eq1" else ">= 1"
        condition = f"ct.tag_value {op}"
    return (
        f"SELECT '{label}' AS v FROM card_tag ct "
        f"WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id} "
        f"AND {condition}"
    )


def _fill_enum(entry: dict, tag_type: str, lock: dict) -> str:
    tag_id = entry["id"]
    if tag_type in ("enum", "number"):
        return (
            f"SELECT ct.tag_value AS v FROM card_tag ct "
            f"WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id} "
            f"AND ct.tag_value > 0"
        )
    elif tag_type == "bitfield":
        # No entry-level values specified — use all bits from tag_enum
        return (
            f"SELECT e.value AS v FROM tag_enum e "
            f"WHERE e.enum_class = 'TAG_CLASS' AND e.variant = 's_classNames' "
            f"AND ({_tag_value_subquery(tag_id)} & (1 << (e.value - 1))) > 0"
        )
    else:
        raise ValueError(f"fill: unsupported tag_type '{tag_type}' for enum_set")


# ── special ──────────────────────────────────────────────────────────────────


def _build_special(special: str, lock: dict) -> str:
    if special == "keyword":
        return (
            "ARRAY(SELECT ct.tag_id FROM card_tag ct "
            "JOIN keyword_text kt ON ct.tag_id = kt.tag_id "
            "WHERE ct.dbf_id = cr.dbf_id "
            "AND (ct.is_reference = FALSE OR ct.is_power_keyword = TRUE) "
            "AND ct.tag_value >= 1 "
            "ORDER BY kt.sort_order)"
        )
    elif special == "ref_keyword":
        return (
            "ARRAY(SELECT ct.tag_id FROM card_tag ct "
            "JOIN keyword_text kt ON ct.tag_id = kt.tag_id "
            "WHERE ct.dbf_id = cr.dbf_id "
            "AND ct.is_reference = TRUE "
            "AND ct.tag_value >= 1 "
            "ORDER BY kt.sort_order)"
        )
    elif special == "race":
        return (
            "ARRAY("
            "SELECT race_id FROM ("
            "SELECT ct.tag_value AS race_id, crace.sort_order "
            "FROM card_tag ct "
            "JOIN card_race crace ON ct.tag_value = crace.race_id "
            "WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 200 "
            "AND ct.tag_value > 0 "
            "UNION "
            "SELECT crace.race_id, crace.sort_order "
            "FROM card_race crace "
            "JOIN card_tag ct ON ct.tag_id = crace.tag_id "
            "WHERE ct.dbf_id = cr.dbf_id AND ct.tag_value >= 1"
            ") _race "
            "ORDER BY sort_order, race_id"
            ")"
        )
    elif special == "class":
        tag_476 = _tag_value_subquery(476)
        return (
            f"CASE WHEN ({tag_476}) > 0 "
            f"THEN ARRAY("
            f"SELECT e.value FROM tag_enum e "
            f"WHERE e.enum_class = 'TAG_CLASS' AND e.variant = 's_classNames' "
            f"AND ({tag_476} & (1 << (e.value - 1))) > 0 "
            f"ORDER BY e.value"
            f") "
            f"ELSE ARRAY("
            f"SELECT ct.tag_value FROM card_tag ct "
            f"WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = 199 "
            f"AND ct.tag_value > 0"
            f") "
            f"END"
        )
    elif special == "set":
        return "cr.set_id"
    elif special == "standard":
        set_ids = _collect_set_ids(lock, "standard")
        if not set_ids:
            return "FALSE"
        ids_str = ", ".join(str(sid) for sid in set_ids)
        return f"cr.set_id IN ({ids_str})"
    elif special == "wild":
        set_ids = _collect_set_ids(lock, "wild")
        if not set_ids:
            return "FALSE"
        ids_str = ", ".join(str(sid) for sid in set_ids)
        return f"cr.set_id IN ({ids_str})"
    else:
        raise ValueError(f"Unknown special: '{special}'")


def _collect_set_ids(lock: dict, key: str) -> list[int]:
    set_section = lock.get("set", {}).get(key, {})
    return sorted(int(k) for k, v in set_section.items() if v)


# ── via — cross-card references ──────────────────────────────────────────────


def _via_tag(source: dict, ftype: str, tag_type: str, lock: dict) -> str:
    """Direct source with via hops.  Uses EXISTS pattern."""
    tag_id = source["id"]
    hops = source["via"]
    condition = _tag_condition_for_via(tag_type, source, lock)

    return _build_via_exists(tag_id, hops, condition, lock, source.get("not", False))


def _via_check_entry(tag_id: int, entry: dict, tag_type: str,
                     condition: str, lock: dict) -> str:
    """Check entry with via hops."""
    hops = entry["via"]
    not_flag = entry.get("not", False)
    return _build_via_exists(tag_id, hops, condition, lock, not_flag)


def _build_via_exists(tag_id: int, hops: list, target_condition: str,
                      lock: dict, not_flag: bool) -> str:
    """Build EXISTS with multi-hop via chain.

    Each hop introduces one JOIN:
      Forward:  ct_h{i}.dbf_id = ct_h{i-1}.tag_value
      Reverse:  ct_h{i}.tag_value = ct_h{i-1}.dbf_id  (+ COUNT = 1 check)

    Target table joins to the last hop.
    """
    n = len(hops)
    tables = []
    joins = []
    where_parts = []
    count_checks = []

    for i, hop in enumerate(hops):
        hop_tag = hop["tag"]
        reverse = hop.get("reverse", False)
        alias = f"ct_h{i}"

        if i == 0:
            # First hop — anchors to cr
            tables.append(f"card_tag {alias}")
            if reverse:
                where_parts.append(
                    f"{alias}.tag_id = {hop_tag} AND {alias}.tag_value = cr.dbf_id"
                )
                count_checks.append(
                    f"(SELECT COUNT(*) FROM card_tag "
                    f"WHERE tag_id = {hop_tag} AND tag_value = cr.dbf_id) = 1"
                )
            else:
                where_parts.append(
                    f"{alias}.dbf_id = cr.dbf_id AND {alias}.tag_id = {hop_tag}"
                )
        else:
            prev = f"ct_h{i - 1}"
            if reverse:
                joins.append(
                    f"JOIN card_tag {alias} ON {alias}.tag_value = {prev}.dbf_id"
                )
                where_parts.append(f"{alias}.tag_id = {hop_tag}")
                count_checks.append(
                    f"(SELECT COUNT(*) FROM card_tag "
                    f"WHERE tag_id = {hop_tag} AND tag_value = {prev}.dbf_id) = 1"
                )
            else:
                joins.append(
                    f"JOIN card_tag {alias} ON {alias}.dbf_id = {prev}.tag_value"
                )
                where_parts.append(f"{alias}.tag_id = {hop_tag}")

    # Target: joins to the last hop
    last = f"ct_h{n - 1}"
    last_reverse = hops[-1].get("reverse", False)
    target_alias = "ct_target"
    if last_reverse:
        joins.append(
            f"JOIN card_tag {target_alias} ON {target_alias}.dbf_id = {last}.dbf_id"
        )
    else:
        joins.append(
            f"JOIN card_tag {target_alias} ON {target_alias}.dbf_id = {last}.tag_value"
        )
    where_parts.append(
        f"{target_alias}.tag_id = {tag_id} AND {target_condition}"
    )

    all_wheres = " AND ".join(where_parts + count_checks)
    from_clause = ", ".join(tables)
    sql = (
        f"EXISTS(SELECT 1 FROM {from_clause} "
        + " ".join(joins)
        + f" WHERE {all_wheres})"
    )
    return f"NOT {sql}" if not_flag else sql


def _tag_condition_for_via(tag_type: str, source: dict, lock: dict) -> str:
    """Build target condition for via without 'ct.' prefix."""
    entry = {"id": source.get("id", 0)}
    for key in ("ge", "le", "in"):
        if key in source:
            entry[key] = source[key]

    cond = _tag_condition(tag_type, entry, lock)
    return cond.replace("ct.tag_value", "ct_target.tag_value")


# ── helpers ──────────────────────────────────────────────────────────────────


def _tag_value_subquery(tag_id: int) -> str:
    return (
        f"(SELECT ct.tag_value FROM card_tag ct "
        f"WHERE ct.dbf_id = cr.dbf_id AND ct.tag_id = {tag_id})"
    )


def _get_tag_info(tag_id_str: str, lock: dict) -> dict:
    return lock.get("tag", {}).get("id", {}).get(tag_id_str, {})
