"""SQL WHERE clause builder — translates QueryAST to parameterized SQL.

Generates SQL for the new narrow-table schema (card_tag JOINs instead of JSONB).
All user values go through psycopg2 %(name)s parameter binding — no string
interpolation of user input.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from .parser import (
    FieldNode,
    QueryAST,
    ScopeNode,
    TextNode,
    parse_number_value,
)

if TYPE_CHECKING:
    from .registry import FieldDef, Registry

# ── Public API ────────────────────────────────────────────────────────────────


def _next_param(prefix: str, params: dict) -> str:
    """Generate a unique parameter name based on current params dict size."""
    return f"{prefix}_{len(params) + 1}"


def build_where(
    ast: QueryAST,
    registry: Registry,
    version_param: str = "%(version_id)s",
) -> tuple[str, dict]:
    """Build a parameterized WHERE clause from the AST.

    Returns (where_clause, params_dict).  where_clause does NOT include the
    "WHERE" keyword — caller prepends it.
    """

    clauses: list[str] = []
    params: dict = {}

    for group in ast.or_groups:
        group_clauses: list[str] = []
        for node in group:
            node_sql = _build_node(node, registry, params)
            if node_sql:
                group_clauses.append(node_sql)

        if group_clauses:
            clauses.append(
                group_clauses[0] if len(group_clauses) == 1
                else "(" + " AND ".join(group_clauses) + ")"
            )

    if not clauses:
        return "TRUE", {}

    if len(clauses) == 1:
        return clauses[0], params
    return "(" + " OR ".join(clauses) + ")", params


def needs_join(ast: QueryAST, registry: Registry) -> dict[str, bool]:
    """Determine which extra tables need to be JOINed for this query.

    Returns dict with keys: card_locale, card_text, card_tag
    """
    result = {"card_locale": False, "card_text": False, "card_tag": False}

    for group in ast.or_groups:
        for node in group:
            if isinstance(node, TextNode):
                result["card_locale"] = True
                result["card_text"] = True
            elif isinstance(node, FieldNode):
                _check_field_node(node, registry, result)
            elif isinstance(node, ScopeNode):
                _check_field_node_for_scope(node, registry, result)

    return result


def _check_field_node(node: FieldNode, registry: Registry, result: dict[str, bool]) -> None:
    fd = node.fd
    if fd is None:
        return
    if fd.source in ("tag", "tag_raw"):
        result["card_tag"] = True
    elif fd.source == "card":
        result["card_locale"] = True
    elif fd.source == "card_text":
        result["card_text"] = True


def _check_field_node_for_scope(node: ScopeNode, registry: Registry, result: dict[str, bool]) -> None:
    fd = node.fd
    if fd is None:
        return
    if fd.source in ("tag", "tag_raw"):
        result["card_tag"] = True
    elif fd.source == "card":
        result["card_locale"] = True
    elif fd.source == "card_text":
        result["card_text"] = True


# ── Node dispatch ─────────────────────────────────────────────────────────────


def _build_node(
    node: FieldNode | TextNode | ScopeNode,
    registry: Registry,
    params: dict,
) -> str | None:
    if isinstance(node, TextNode):
        return _build_fulltext(node.value, params)
    if isinstance(node, ScopeNode):
        return _build_scope(node, registry, params)
    if isinstance(node, FieldNode):
        if not node.value and not node.negated:
            return None
        return _build_field(node, registry, params)
    return None


# ── Full-text search ──────────────────────────────────────────────────────────


def _build_fulltext(value: str, params: dict) -> str:
    """Full-text search across name(zhCN+enUS), plain_text(zhCN+enUS), guid, and dbfid."""
    p_like = _next_param("ft", params)
    params[p_like] = f"%{value}%"

    parts = [
        f"cl_zh.name ILIKE %({p_like})s",
        f"cl_en.name ILIKE %({p_like})s",
        f"ct_zh.plain_text ILIKE %({p_like})s",
        f"ct_en.plain_text ILIKE %({p_like})s",
    ]

    # GUID
    p_guid = _next_param("ftguid", params)
    params[p_guid] = f"%{value}%"
    parts.append(f"cr.guid ILIKE %({p_guid})s")

    # Pure number → also match dbf_id exactly
    if value.isdigit():
        p_dbfid = _next_param("ftdbf", params)
        params[p_dbfid] = int(value)
        parts.append(f"cr.dbf_id = %({p_dbfid})s")

    return "(" + " OR ".join(parts) + ")"


# ── Field dispatch ────────────────────────────────────────────────────────────


def _build_field(
    node: FieldNode,
    registry: Registry,
    params: dict,
) -> str | None:
    fd = node.fd
    if fd is None:
        return _build_fulltext(f"{node.field}:{node.value}", params)

    if fd.source == "tag":
        return _build_tag(node, fd, registry, params)
    elif fd.source == "tag_raw":
        return _build_tag_number(node, fd.tag_id or 0, fd, registry, params)
    elif fd.source == "card":
        return _build_card_field(node, fd, params)
    elif fd.source == "card_text":
        return _build_card_text(node, fd, params)
    elif fd.source == "set":
        return _build_set(node, fd, registry, params)
    elif fd.source == "special":
        return _build_special(node, fd, params)

    return None


# ── Tag field SQL ─────────────────────────────────────────────────────────────


def _build_tag(
    node: FieldNode,
    fd: FieldDef,
    registry: Registry,
    params: dict,
) -> str | None:
    tag_id = fd.tag_id
    if tag_id is None:
        return None

    if fd.type == "number":
        return _build_tag_number(node, tag_id, fd, registry, params)
    elif fd.type == "enum":
        return _build_tag_enum(node, tag_id, fd, registry, params)
    elif fd.type == "bitfield":
        return _build_tag_bitfield(node, tag_id, fd, registry, params)
    elif fd.type == "boolean":
        return _build_tag_boolean(node, tag_id, fd, params)

    # Default: treat as number
    return _build_tag_number(node, tag_id, fd, registry, params)


def _tag_table_alias(tag_id: int) -> str:
    return f"t{tag_id}"


def _build_tag_number(
    node: FieldNode,
    tag_id: int,
    fd: FieldDef,
    registry: Registry,
    params: dict,
) -> str | None:
    parsed = parse_number_value(node.value)
    if parsed is None:
        return None

    op_type, data = parsed
    alias = _tag_table_alias(tag_id)

    if op_type == "is_null":
        expr = (
            f"NOT EXISTS (SELECT 1 FROM card_tag t "
            f"WHERE cr.version_id = t.version_id AND cr.dbf_id = t.dbf_id "
            f"AND t.tag_id = {tag_id})"
        )
        return f"NOT ({expr})" if node.negated else expr

    # compound
    nullable = data["nullable"]
    conds = data["conditions"]

    cond_sqls: list[str] = []
    for op_name, v1, v2 in conds:
        if op_name == "eq":
            p = _next_param("tag", params)
            params[p] = v1
            cond_sqls.append(f"{alias}.tag_value = %({p})s")
        elif op_name == "gt":
            p = _next_param("tag", params)
            params[p] = v1
            cond_sqls.append(f"{alias}.tag_value > %({p})s")
        elif op_name == "lt":
            p = _next_param("tag", params)
            params[p] = v1
            cond_sqls.append(f"{alias}.tag_value < %({p})s")
        elif op_name == "gte":
            p = _next_param("tag", params)
            params[p] = v1
            cond_sqls.append(f"{alias}.tag_value >= %({p})s")
        elif op_name == "lte":
            p = _next_param("tag", params)
            params[p] = v1
            cond_sqls.append(f"{alias}.tag_value <= %({p})s")
        elif op_name == "between":
            p1 = _next_param("tag", params)
            p2 = _next_param("tag", params)
            params[p1] = v1
            params[p2] = v2
            cond_sqls.append(
                f"{alias}.tag_value >= %({p1})s AND {alias}.tag_value <= %({p2})s"
            )

    if not cond_sqls:
        return None

    inner = "(" + " OR ".join(f"({c})" for c in cond_sqls) + ")" if len(cond_sqls) > 1 else cond_sqls[0]

    if nullable:
        inner = (
            f"({inner} OR NOT EXISTS (SELECT 1 FROM card_tag t "
            f"WHERE cr.version_id = t.version_id AND cr.dbf_id = t.dbf_id "
            f"AND t.tag_id = {tag_id}))"
        )

    # Apply synthetic expansion (number fields don't use this, but
    # enum-origin synthetic fields might have number-form queries through
    # enum value → ID fallback in tag_lookup)
    if fd.synthetic:
        inner = _expand_synthetic(tag_id, fd.synthetic, inner, [], params)

    # Nullable expressions (with NOT EXISTS) are already complete — no
    # extra EXISTS wrapper.  Non-nullable expressions get the EXISTS wrapper.
    if not nullable:
        inner = (
            f"EXISTS (SELECT 1 FROM card_tag {alias} "
            f"WHERE cr.version_id = {alias}.version_id AND cr.dbf_id = {alias}.dbf_id "
            f"AND {alias}.tag_id = {tag_id} AND {inner})"
        )

    if node.negated:
        return f"NOT ({inner})"

    return inner


def _build_tag_enum(
    node: FieldNode,
    tag_id: int,
    fd: FieldDef,
    registry: Registry,
    params: dict,
) -> str | None:
    value = node.value
    enum_map = registry.enum_labels.get(tag_id, {})

    # Try exact label match
    matched_ids: list[int] = []
    vlower = value.lower()
    for label, vid in enum_map.items():
        if label == vlower:
            matched_ids.append(vid)

    if not matched_ids:
        # Try substring match
        for label, vid in enum_map.items():
            if vlower in label:
                matched_ids.append(vid)

    if not matched_ids:
        # Try raw ID
        if value.isdigit() or (value.startswith("-") and value[1:].isdigit()):
            matched_ids.append(int(value))
        else:
            # Unknown enum value — fallback to ILIKE substring on tag_value
            p = _next_param("enum", params)
            params[p] = f"%{value}%"
            inner = (
                f"EXISTS (SELECT 1 FROM card_tag {_tag_table_alias(tag_id)} "
                f"WHERE cr.version_id = {_tag_table_alias(tag_id)}.version_id "
                f"AND cr.dbf_id = {_tag_table_alias(tag_id)}.dbf_id "
                f"AND {_tag_table_alias(tag_id)}.tag_id = {tag_id} "
                f"AND {_tag_table_alias(tag_id)}.tag_value::text ILIKE %({p})s)"
            )
            return f"NOT ({inner})" if node.negated else inner

    alias = _tag_table_alias(tag_id)

    if len(matched_ids) == 1:
        p = _next_param("enum", params)
        params[p] = matched_ids[0]
        inner = f"{alias}.tag_value = %({p})s"
    else:
        placeholders = []
        for mid in matched_ids:
            p = _next_param("enum", params)
            params[p] = mid
            placeholders.append(f"{alias}.tag_value = %({p})s")
        inner = "(" + " OR ".join(placeholders) + ")"

    # Synthetic expansion
    if fd.synthetic and matched_ids:
        inner = _expand_synthetic(tag_id, fd.synthetic, inner, matched_ids, params)

    inner = (
        f"EXISTS (SELECT 1 FROM card_tag {alias} "
        f"WHERE cr.version_id = {alias}.version_id AND cr.dbf_id = {alias}.dbf_id "
        f"AND {alias}.tag_id = {tag_id} AND {inner})"
    )

    if node.negated:
        return f"NOT ({inner})"
    return inner


def _build_tag_bitfield(
    node: FieldNode,
    tag_id: int,
    fd: FieldDef,
    registry: Registry,
    params: dict,
) -> str | None:
    """Bitfield tag: 多职业:法师 → ((tag_value >> (value-1)) & 1) = 1."""
    value = node.value
    enum_map = registry.enum_labels.get(tag_id, {})

    # Try exact label match
    matched_ids: list[int] = []
    vlower = value.lower()
    for label, vid in enum_map.items():
        if label == vlower:
            matched_ids.append(vid)

    if not matched_ids:
        for label, vid in enum_map.items():
            if vlower in label:
                matched_ids.append(vid)

    if not matched_ids:
        if value.isdigit() or (value.startswith("-") and value[1:].isdigit()):
            matched_ids.append(int(value))
        else:
            return f"FALSE /* unknown bitfield value: {value} */"

    bits: list[int] = [mid - 1 for mid in matched_ids]
    alias = _tag_table_alias(tag_id)

    bit_conds = [f"(({alias}.tag_value >> {b}) & 1) = 1" for b in bits]
    inner = "(" + " AND ".join(bit_conds) + ")" if len(bit_conds) > 1 else bit_conds[0]

    inner = (
        f"EXISTS (SELECT 1 FROM card_tag {alias} "
        f"WHERE cr.version_id = {alias}.version_id AND cr.dbf_id = {alias}.dbf_id "
        f"AND {alias}.tag_id = {tag_id} AND {inner})"
    )

    if node.negated:
        return f"NOT ({inner})"
    return inner


def _build_tag_boolean(
    node: FieldNode,
    tag_id: int,
    fd: FieldDef,
    params: dict,
) -> str | None:
    value = node.value.lower()
    if value in ("true",):
        val = 1
    elif value in ("false",):
        val = 0
    elif value.isdigit() or (value.startswith("-") and value[1:].isdigit()):
        val = int(value)
    else:
        return None

    # bool_kind determines comparison: "eq1" → = 1, "ge1" → >= 1
    bool_kind = fd.bool_kind or "eq1"
    if bool_kind == "ge1":
        op = ">="
    else:
        op = "="

    p = _next_param("bool", params)
    params[p] = val
    alias = _tag_table_alias(tag_id)

    inner = (
        f"EXISTS (SELECT 1 FROM card_tag {alias} "
        f"WHERE cr.version_id = {alias}.version_id AND cr.dbf_id = {alias}.dbf_id "
        f"AND {alias}.tag_id = {tag_id} AND {alias}.tag_value {op} %({p})s)"
    )

    if node.negated:
        return f"NOT ({inner})"
    return inner


def _expand_synthetic(
    tag_id: int,
    synthetic: dict,
    inner: str,
    matched_ids: list[int],
    params: dict,
) -> str:
    """Expand a synthetic field condition to include the secondary encoding."""
    mode = synthetic.get("mode")

    if mode == "bitmask":
        multi_tag = synthetic["multi_tag"]
        extras: list[str] = []
        for mid in matched_ids:
            bit = mid - 1
            extras.append(
                f"EXISTS (SELECT 1 FROM card_tag tbm "
                f"WHERE cr.version_id = tbm.version_id AND cr.dbf_id = tbm.dbf_id "
                f"AND tbm.tag_id = {multi_tag} "
                f"AND ((tbm.tag_value >> {bit}) & 1) = 1)"
            )
        inner = "(" + inner + " OR " + " OR ".join(extras) + ")"

        # Special: 中立(value=12) → must NOT have multi_tag
        if 12 in matched_ids:
            neutral_cond = (
                f"NOT EXISTS (SELECT 1 FROM card_tag tbm "
                f"WHERE cr.version_id = tbm.version_id AND cr.dbf_id = tbm.dbf_id "
                f"AND tbm.tag_id = {multi_tag} AND tbm.tag_value > 0)"
            )
            inner = f"({inner}) AND ({neutral_cond})"

        return inner

    if mode == "bool_tags":
        race_tags = synthetic.get("race_tags", {})
        extras: list[str] = []
        for mid in matched_ids:
            race_tag_id = race_tags.get(mid)
            if race_tag_id is not None:
                extras.append(
                    f"EXISTS (SELECT 1 FROM card_tag tr "
                    f"WHERE cr.version_id = tr.version_id AND cr.dbf_id = tr.dbf_id "
                    f"AND tr.tag_id = {race_tag_id} AND tr.tag_value = 1)"
                )
        if extras:
            inner = "(" + inner + " OR " + " OR ".join(extras) + ")"

        return inner

    return inner


# ── Card field SQL (card_locale) ──────────────────────────────────────────────


def _card_field_path(fd: FieldDef) -> str | None:
    """Map FieldDef to card_locale column name."""
    name = fd.name.lower()
    if name in ("m_name",) or "名称" in fd.aliases or "name" in fd.aliases:
        return "name"
    if name == "m_shortname":
        return "short_name"
    if name in ("m_artistname",) or "艺术家" in fd.aliases or "artist" in fd.aliases:
        return None  # artist_name is on card_raw, not card_locale
    if name in ("m_flavortext",) or "趣味描述" in fd.aliases or "flavor" in fd.aliases:
        return "flavor_text"
    if name in ("m_howtogetcard",):
        return "how_to_get"
    return None


def _build_card_field(
    node: FieldNode,
    fd: FieldDef,
    params: dict,
) -> str | None:
    value = node.value
    col = _card_field_path(fd)

    # m_artistName → card_raw.artist_name column
    if fd.name.lower() == "m_artistname" or any(
        a.lower() in ("艺术家", "artist") for a in fd.aliases
    ):
        if value.startswith("="):
            p = _next_param("card", params)
            params[p] = value[1:]
            expr = f"cr.artist_name = %({p})s"
        elif value.startswith("^"):
            p = _next_param("card", params)
            params[p] = f"{value[1:]}%"
            expr = f"cr.artist_name ILIKE %({p})s"
        elif value.startswith("/") and value.endswith("/") and len(value) > 2:
            try:
                re.compile(value[1:-1])
            except re.error:
                return None
            p = _next_param("card", params)
            params[p] = value[1:-1]
            expr = f"cr.artist_name ~ %({p})s"
        else:
            p = _next_param("card", params)
            params[p] = f"%{value}%"
            expr = f"cr.artist_name ILIKE %({p})s"
        return f"NOT ({expr})" if node.negated else expr

    if col is None:
        return None

    if value.startswith("="):
        p = _next_param("card", params)
        params[p] = value[1:]
        expr = f"(cl_zh.{col} = %({p})s OR cl_en.{col} = %({p})s)"
    elif value.startswith("^"):
        p = _next_param("card", params)
        params[p] = f"{value[1:]}%"
        expr = f"(cl_zh.{col} ILIKE %({p})s OR cl_en.{col} ILIKE %({p})s)"
    elif value.startswith("/") and value.endswith("/") and len(value) > 2:
        try:
            re.compile(value[1:-1])
        except re.error:
            return None
        p = _next_param("card", params)
        params[p] = value[1:-1]
        expr = f"(cl_zh.{col} ~ %({p})s OR cl_en.{col} ~ %({p})s)"
    else:
        p = _next_param("card", params)
        params[p] = f"%{value}%"
        expr = f"(cl_zh.{col} ILIKE %({p})s OR cl_en.{col} ILIKE %({p})s)"

    return f"NOT ({expr})" if node.negated else expr


def _build_card_text(
    node: FieldNode,
    fd: FieldDef,
    params: dict,
) -> str | None:
    value = node.value
    # m_textInHand / raw_text → card_text.raw_text; 描述 → card_text.plain_text
    col = "raw_text" if fd.name == "m_textInHand" else "plain_text"

    if value.startswith("="):
        p = _next_param("ct", params)
        params[p] = value[1:]
        expr = f"(ct_zh.{col} = %({p})s OR ct_en.{col} = %({p})s)"
    elif value.startswith("^"):
        p = _next_param("ct", params)
        params[p] = f"{value[1:]}%"
        expr = f"(ct_zh.{col} ILIKE %({p})s OR ct_en.{col} ILIKE %({p})s)"
    elif value.startswith("/") and value.endswith("/") and len(value) > 2:
        try:
            re.compile(value[1:-1])
        except re.error:
            return None
        p = _next_param("ct", params)
        params[p] = value[1:-1]
        expr = f"(ct_zh.{col} ~ %({p})s OR ct_en.{col} ~ %({p})s)"
    else:
        p = _next_param("ct", params)
        params[p] = f"%{value}%"
        expr = f"(ct_zh.{col} ILIKE %({p})s OR ct_en.{col} ILIKE %({p})s)"

    return f"NOT ({expr})" if node.negated else expr


# ── Set field SQL ─────────────────────────────────────────────────────────────


def _build_set(
    node: FieldNode,
    fd: FieldDef,
    registry: Registry,
    params: dict,
) -> str | None:
    value = node.value

    if fd.name == "set_id":
        if not value.isdigit():
            return None
        p = _next_param("set", params)
        params[p] = int(value)
        expr = f"cr.set_id = %({p})s"
        return f"NOT ({expr})" if node.negated else expr

    if fd.name == "系列":
        if value.isdigit():
            p = _next_param("set", params)
            params[p] = int(value)
            expr = f"cr.set_id = %({p})s"
            return f"NOT ({expr})" if node.negated else expr
        # Match by name
        set_id = registry.set_lookup.get(value.lower())
        if set_id is not None:
            p = _next_param("set", params)
            params[p] = set_id
            expr = f"cr.set_id = %({p})s"
            return f"NOT ({expr})" if node.negated else expr
        # Substring match
        for sname, sid in registry.set_lookup.items():
            if value.lower() in sname:
                p = _next_param("set", params)
                params[p] = sid
                expr = f"cr.set_id = %({p})s"
                return f"NOT ({expr})" if node.negated else expr
        return "FALSE"

    if fd.name == "is_standard":
        ids = registry.set_standard_ids
        if not ids:
            return "TRUE" if value.lower() != "true" else "FALSE"
        if value.lower() == "true":
            expr = f"cr.set_id IN ({','.join(str(i) for i in ids)})"
        else:
            expr = f"cr.set_id NOT IN ({','.join(str(i) for i in ids)})"
        return f"NOT ({expr})" if node.negated else expr

    if fd.name == "is_wild":
        ids = registry.set_wild_ids
        if not ids:
            return "TRUE" if value.lower() != "true" else "FALSE"
        if value.lower() == "true":
            expr = f"cr.set_id IN ({','.join(str(i) for i in ids)})"
        else:
            expr = f"cr.set_id NOT IN ({','.join(str(i) for i in ids)})"
        return f"NOT ({expr})" if node.negated else expr

    return None


# ── Special field SQL ─────────────────────────────────────────────────────────


def _build_special(
    node: FieldNode,
    fd: FieldDef,
    params: dict,
) -> str | None:
    value = node.value

    if fd.name == "dbfid":
        if not value.isdigit():
            return None
        p = _next_param("dbf", params)
        params[p] = int(value)
        expr = f"cr.dbf_id = %({p})s"
    elif fd.name == "guid":
        p = _next_param("guid", params)
        params[p] = f"%{value}%"
        expr = f"cr.guid ILIKE %({p})s"
    else:
        return None

    return f"NOT ({expr})" if node.negated else expr


# ── Scope ─────────────────────────────────────────────────────────────────────


def _build_scope(
    node: ScopeNode,
    registry: Registry,
    params: dict,
) -> str | None:
    """Build SQL for 「」 scope: distribute field name to inner OR groups."""
    fd = node.fd
    if fd is None:
        return None

    clauses: list[str] = []
    for group in node.or_groups:
        group_clauses: list[str] = []
        for inner_node in group:
            if isinstance(inner_node, FieldNode):
                rewritten = FieldNode(
                    field=node.field,
                    value=inner_node.value,
                    negated=inner_node.negated,
                    tag_id=node.tag_id,
                    fd=node.fd,
                )
                sql = _build_field(rewritten, registry, params)
            elif isinstance(inner_node, TextNode):
                rewritten = FieldNode(
                    field=node.field,
                    value=inner_node.value,
                    negated=False,
                    tag_id=node.tag_id,
                    fd=node.fd,
                )
                sql = _build_field(rewritten, registry, params)
            else:
                continue

            if sql:
                group_clauses.append(sql)

        if group_clauses:
            clauses.append(
                group_clauses[0] if len(group_clauses) == 1
                else "(" + " AND ".join(group_clauses) + ")"
            )

    if not clauses:
        return None

    result = clauses[0] if len(clauses) == 1 else "(" + " OR ".join(clauses) + ")"
    if node.negated:
        return f"NOT ({result})"
    return result
