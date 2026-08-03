"""搜索 API — 接收前端切好的字符串分组 → 解析 → SQL → 查库 → 返回结果。"""

import tomllib

from fastapi import APIRouter, Request

from src.server.api.text_diff import diff_html_text
from src.server.infra.card_asset_registry import card_asset_registry
from src.server.infra.card_views import card_views as _cv
from src.server.infra.composite_registry import composite_registry
from src.server.infra.special_field_registry import special_field_registry
from src.server.infra.tag_registry import tag_registry
from src.server.search.parser import (
    parse, parse_order_by, _find_colon, _split_inner,
)
from src.server.search.sql_builder import build_where, build_order_by, Params
from src.infra.pg import connect
from src.infra.paths import paths

router = APIRouter(prefix="/api")

# 搜索分页防护——防单请求拉全库+大 offset 扫描+灾难性正则拖垮 PG
_MAX_LIMIT = 200
_MAX_OFFSET = 10_000
_SEARCH_TIMEOUT_MS = 5_000  # 单次搜索查询超时（毫秒）


def _clamp_pagination(body: dict, diagnostics: dict) -> tuple[int, int]:
    """校验并钳制分页参数，超出范围写 warnings。"""
    limit = body.get("limit", 50)
    offset = body.get("offset", 0)
    if limit > _MAX_LIMIT:
        diagnostics.setdefault("warnings", []).append(
            {"reason": f"limit {limit} 超出上限，已截断为 {_MAX_LIMIT}"}
        )
        limit = _MAX_LIMIT
    if offset > _MAX_OFFSET:
        diagnostics.setdefault("warnings", []).append(
            {"reason": f"offset {offset} 超出上限，已截断为 {_MAX_OFFSET}"}
        )
        offset = _MAX_OFFSET
    return limit, offset


def _set_statement_timeout(conn):
    """为搜索连接设置语句超时，防灾难性正则/复杂查询拖垮 PG。"""
    cur = conn.cursor()
    try:
        cur.execute(f"SET LOCAL statement_timeout = {_SEARCH_TIMEOUT_MS}")
    finally:
        cur.close()


# ── 辅助：TOML 展平格式 → parser 嵌套格式 ─────────────────────────────

# atom 字段名集合（条件表中出现了这些字段说明 atom 已被展平）
_ATOM_FIELDS = {"labels", "op", "format"}


def _unwrap_toml_condition(cond: dict) -> dict:
    """将 TOML 展平的条件转回 parser 的 values 嵌套格式。"""
    atom_keys = _ATOM_FIELDS & set(cond.keys())
    if not atom_keys:
        return cond  # boolean condition, no values needed

    atom = {k: cond.pop(k) for k in atom_keys}

    # NumberAtom：抽 op 后还要连带抽 value / low / high
    if "op" in atom_keys:
        for k in ("value", "low", "high"):
            if k in cond:
                atom[k] = cond.pop(k)
        # "in" op expects `values` list, TOML gives single `value`
        if atom.get("op") == "in" and "value" in atom:
            atom["values"] = [atom.pop("value")]

    # 公共 atom 字段
    for k in ("negated",):
        if k in cond:
            atom[k] = cond.pop(k)

    cond["values"] = ((atom,),)
    return cond


def _unwrap_view_conditions(view_conditions: list[list[dict]]) -> list[list[dict]]:
    """批量转换 view conditions 中的 TOML 展平格式。"""
    return [[_unwrap_toml_condition(dict(c)) for c in g] for g in view_conditions]

# ── 表格视图配置 ────────────────────────────────────────────────────────────

def _load_table_view_config(config_name: str) -> list[dict]:
    """加载 table_views/{config_name}.toml，返回列配置列表（保持文件顺序）。"""
    path = paths.root() / "config" / "table_views" / f"{config_name}.toml"
    with open(path, "rb") as f:
        data = tomllib.load(f)
    columns: list[dict] = []
    for key, cfg in data.get("columns", {}).items():
        entry = {"key": key}
        entry.update(cfg)
        columns.append(entry)
    return columns


# ── 辅助：输入格式归一化 ──────────────────────────────────────────────────


def _normalize_input(or_groups: list) -> tuple[list[list[str]], list[list[bool]]]:
    """归一化输入 → (texts, enabled_flags)。

    支持两种格式：
    - string[][] → 全部 enabled
    - [{"text": str, "enabled": bool}][][] → 按 enabled 拆分
    """
    texts: list[list[str]] = []
    enabled: list[list[bool]] = []

    for group in or_groups:
        group_texts: list[str] = []
        group_enabled: list[bool] = []
        for unit in group:
            if isinstance(unit, dict):
                group_texts.append(unit.get("text", ""))
                group_enabled.append(unit.get("enabled", True))
            else:
                group_texts.append(str(unit))
                group_enabled.append(True)
        texts.append(group_texts)
        enabled.append(group_enabled)

    return texts, enabled


# ── 分类：原始字符串 → 结构化 unit（前端 chip 渲染用）───────────────────
# _find_colon / _split_inner 从 search/parser.py 导入


def _classify(raw: str) -> dict:
    """将原始字符串分类为 fulltext / field / scope / error。"""
    colon_at = _find_colon(raw)
    if colon_at < 0:
        return {"kind": "fulltext", "value": raw}

    field = raw[:colon_at].strip()
    rest = raw[colon_at + 1:]

    if not field:
        return {"kind": "error", "raw": raw, "reason": "缺少字段名"}

    scope_idx = rest.find('\u300c')
    if scope_idx >= 0:
        prefix = rest[:scope_idx]
        close_idx = rest.find('\u300d', scope_idx + 1)
        if close_idx < 0:
            return {"kind": "error", "raw": raw, "reason": "「未闭合"}
        inner = rest[scope_idx + 1:close_idx]
        if '\u300c' in inner:
            return {"kind": "error", "raw": raw, "reason": "嵌套的「"}
        return {
            "kind": "scope",
            "field": field,
            "prefix": prefix,
            "inner": {"or_groups": _split_inner(inner)},
        }

    return {"kind": "field", "field": field, "value": rest}


# ── 字段名查表（前端 chip 渲染用）────────────────────────────────────────


def _lookup_field(name: str) -> str | None:
    """按优先级查字段名：tag → card_asset → (set / special / composite 待接入)。"""
    if tag_registry.find_tag(name) is not None:
        return "tag"
    if card_asset_registry.find_field(name) is not None:
        return "card_asset"
    return None


# ── 解析 + 验证 ─────────────────────────────────────────────────────────


def _process_groups(raw_groups: list[list[str]]) -> dict:
    """分类 → 验证 → 返回 {groups, diagnostics, rejected_at}。"""
    warnings: list[dict] = []
    groups: list[list[dict]] = []
    rejected_at: dict[str, bool] = {}
    applied = 0
    rejected = 0

    for gi, raw_group in enumerate(raw_groups):
        parsed_units: list[dict] = []
        for ui, raw in enumerate(raw_group):
            unit = _classify(raw)
            key = f"{gi},{ui}"

            if unit["kind"] == "error":
                warnings.append({
                    "group_idx": gi, "unit_idx": ui,
                    "reason": unit.get("reason", "解析错误"),
                })
                rejected_at[key] = True
                rejected += 1
                parsed_units.append(unit)
                continue

            if unit["kind"] == "fulltext":
                parsed_units.append(unit)
                applied += 1
                continue

            if unit["kind"] == "field":
                field_name = unit.get("field", "")
                if _lookup_field(field_name) is None:
                    warnings.append({
                        "group_idx": gi, "unit_idx": ui,
                        "reason": f"未知字段: {field_name}",
                    })
                    rejected_at[key] = True
                    rejected += 1
                else:
                    applied += 1
                parsed_units.append(unit)
                continue

            if unit["kind"] == "scope":
                field_name = unit.get("field", "")
                if _lookup_field(field_name) is None:
                    warnings.append({
                        "group_idx": gi, "unit_idx": ui,
                        "reason": f"未知字段: {field_name}",
                    })
                    rejected_at[key] = True
                    rejected += 1
                    parsed_units.append(unit)
                    continue

                # 递归验证 inner
                inner = unit.get("inner") or {}
                inner_raw = inner.get("or_groups", [])
                inner_result = _process_groups(inner_raw)
                if inner_result["rejected"] > 0:
                    warnings.append({
                        "group_idx": gi, "unit_idx": ui,
                        "reason": "作用域内含无效条件",
                    })
                    rejected_at[key] = True
                    rejected += 1
                else:
                    applied += 1
                parsed_units.append(unit)
                continue

            # 未知 kind
            warnings.append({
                "group_idx": gi, "unit_idx": ui,
                "reason": f"无法识别的单元类型: {unit.get('kind', '')}",
            })
            rejected_at[key] = True
            rejected += 1
            parsed_units.append(unit)

        groups.append(parsed_units)

    return {
        "groups": groups,
        "diagnostics": {"applied": applied, "rejected": rejected, "warnings": warnings},
        "rejected_at": rejected_at,
    }


def _resolve_enum_variant(field_name: str) -> str | None:
    """解析字段名 → tag_enum variant 名。非 enum/bitfield 字段返回 None。"""
    from src.server.search.field_resolver import _resolve_field

    resolved = _resolve_field(field_name)
    if resolved is None:
        return None

    # tag enum / bitfield
    if resolved.tag_id is not None:
        tag_meta = tag_registry.data["tags"].get(str(resolved.tag_id), {})
        return tag_meta.get("enum_ref") or tag_meta.get("bit_enum") or None

    # special fields → variant
    si = resolved.field_key
    if si == "classes":
        return "s_classNames"
    elif si == "race":
        return "s_raceNames"
    elif si in ("keywords", "ref_keywords"):
        return "_keywords"  # 特殊标记，不走 tag_enum

    return None


# ── 版本缓存 ──────────────────────────────────────────────────────────────

_latest_version_id: int | None = None


def _get_latest_version_id() -> int:
    global _latest_version_id
    if _latest_version_id is not None:
        return _latest_version_id
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id FROM version ORDER BY id DESC LIMIT 1")
        _latest_version_id = cur.fetchone()[0]
        return _latest_version_id
    finally:
        conn.close()


# ── API ─────────────────────────────────────────────────────────────────


@router.get("/search/fields")
async def search_fields(q: str = "", limit: int = 8):
    """字段名前缀补全。依次查询 tag / card_asset / composite / special 四个 registry。

    Query:
      q: 前缀搜索词
      limit: 最多返回条数（默认 8）

    Response:
      {"fields": [{"name": "费用", "type": "tag", "detail": "tag #48 COST"}, ...]}
    """
    if not q or not q.strip():
        return {"fields": []}

    prefix = q.strip()
    limit = max(1, min(limit, 20))

    results: list[dict] = []
    results.extend(tag_registry.prefix_search(prefix, limit))
    results.extend(card_asset_registry.prefix_search(prefix, limit))
    results.extend(composite_registry.prefix_search(prefix, limit))
    results.extend(special_field_registry.prefix_search(prefix, limit))

    results.sort(key=lambda m: m["name"].lower())
    return {"fields": results[:limit]}


@router.get("/search/values")
async def search_values(field: str = "", q: str = "", limit: int = 8):
    """右值 label 前缀补全。根据字段名解析 enum variant，返回匹配的 label。

    Query:
      field: 字段名（如 "职业"、"稀有度"、"法术派系"）
      q:     前缀搜索词
      limit: 最多返回条数（默认 8）

    Response:
      {"values": [{"label": "法师", "value": 4}, ...]}
    """
    if not field or not field.strip():
        return {"values": []}

    field_name = field.strip()
    limit = max(1, min(limit, 20))
    q_lower = (q or "").strip().lower()

    variant = _resolve_enum_variant(field_name)
    if variant is None:
        return {"values": []}

    if variant == "_keywords":
        from src.server.infra.keyword_text import keyword_text as _kt
        all_labels = {v.name: k for k, v in _kt._by_tag_id.items()}
        if not q_lower:
            results = [{"label": name, "value": tid} for name, tid in sorted(all_labels.items())[:limit]]
        else:
            results = [{"label": name, "value": tid}
                       for name, tid in sorted(all_labels.items())
                       if name.lower().startswith(q_lower)][:limit]
        return {"values": results}

    from src.server.infra.tag_enum import tag_enum
    all_labels = tag_enum.labels(variant)
    if not all_labels:
        return {"values": []}

    results: list[dict] = []
    for v, locales in all_labels.items():
        label_zh = locales.get("zhCN", "")
        if not label_zh:
            continue
        if not q_lower or label_zh.lower().startswith(q_lower):
            results.append({"label": label_zh, "value": v})

    results.sort(key=lambda m: m["label"])
    return {"values": results[:limit]}


@router.post("/search/parse")
async def search_parse(request: Request):
    """解析 + 验证搜索输入，不查库。

    Request:
      {"or_groups": [["费用:>5"], ["火球"]], "order_by": [{"text": "dbf_id", "desc": false}]}
      或
      {"or_groups": [[{"text": "费用:>5", "enabled": true}]], "order_by": [...]}

    Response:
      {"applied": N, "rejected": K, "warnings": [...], "rejected_at": {...},
       "order_warnings": [...]}
    """
    body = await request.json()
    raw = body.get("or_groups", [])

    texts, enabled = _normalize_input(raw)

    # 解析全部（含 disabled）以产出完整 diagnostics
    all_conditions, diagnostics = parse(texts)

    # 构建 rejected_at（从 diagnostics.warnings 提取）
    rejected_at: dict[str, bool] = {}
    for w in diagnostics["warnings"]:
        rejected_at[f"{w['group_idx']},{w['unit_idx']}"] = True

    # 解析排序
    order_units = body.get("order_by", [])
    _, order_warnings = parse_order_by(order_units)

    return {
        "applied": diagnostics["applied"],
        "rejected": diagnostics["rejected"],
        "warnings": diagnostics["warnings"],
        "rejected_at": rejected_at,
        "order_warnings": order_warnings,
    }


@router.post("/cards/search")
async def cards_search(request: Request):
    """搜索卡牌：解析 → SQL → 查库 → 返回。

    Request:
      {"or_groups": [["费用:>5", "种族:鱼人"], ["火球"]], "offset": 0, "limit": 50}
      或
      {"or_groups": [[{"text": "费用:>5", "enabled": true}]], "offset": 0, "limit": 50}
      或
      {"view": "standard", "offset": 0, "limit": 50}

    Response:
      {"cards": [{"dbf_id": int, "name": str, "cost": int|null, "card_type": str|null, ...}],
       "total": N,
       "diagnostics": {...}}
    """
    body = await request.json()
    raw = body.get("or_groups", [])
    view_id = body.get("view")

    texts, enabled_flags = _normalize_input(raw)
    diagnostics = {"applied": 0, "rejected": 0, "warnings": []}

    # ── view 背景条件 ──
    view_conditions: list[list[dict]] | None = None
    view_active = False
    view = None
    if view_id:
        view_active = True
        view = _cv.get(view_id)
        if view is None:
            return {"cards": [], "total": 0, "diagnostics": {"applied": 0, "rejected": 1, "warnings": [{"reason": f"未知视图: {view_id}"}]}}
        view_groups = view.get("groups", [])
        if view_groups:
            view_conditions = [list(g["conditions"]) for g in view_groups]
            view_conditions = _unwrap_view_conditions(view_conditions)

    # ── 搜索条件 ──
    search_conditions: list[list[dict]] | None = None
    if raw:
        texts, enabled_flags = _normalize_input(raw)
        enabled_texts: list[list[str]] = []
        for gi, group in enumerate(texts):
            enabled_group: list[str] = []
            for ui, text in enumerate(group):
                if enabled_flags[gi][ui]:
                    enabled_group.append(text)
            if enabled_group:
                enabled_texts.append(enabled_group)

        _, diagnostics = parse(texts)

        if enabled_texts:
            search_conditions, _ = parse(enabled_texts)

    # ── 合并 view + search ──
    vc = view_conditions  # None | list[list[dict]]
    sc = search_conditions  # None | list[list[dict]]

    if vc and sc:
        query_conditions = []
        for sg in sc:
            query_conditions.append(list(vc[0]) + list(sg))
        for vg in vc[1:]:
            for sg in sc:
                query_conditions.append(list(vg) + list(sg))
        diagnostics = {"applied": sum(len(g) for g in query_conditions), "rejected": diagnostics.get("rejected", 0), "warnings": diagnostics.get("warnings", [])}
    elif vc:
        query_conditions = vc
        diagnostics = {"applied": sum(len(g) for g in query_conditions), "rejected": 0, "warnings": []}
    elif sc:
        query_conditions = sc
    elif view_active:
        # view 激活但无过滤条件（如 all_cards）
        query_conditions = []
    else:
        return {"cards": [], "total": 0, "diagnostics": diagnostics}

    # 版本：请求可指定 version_id，否则用缓存的最新版本
    version_id = body.get("version_id")
    if version_id is None:
        version_id = _get_latest_version_id()

    # ── 排序 ──
    order_raw = body.get("order_by", [])
    if not order_raw and view and view.get("order_by"):
        order_raw = view["order_by"]
    order_fields, order_warnings = parse_order_by(order_raw)
    if order_warnings:
        diagnostics.setdefault("warnings", []).extend(
            {"reason": f"排序: {w['reason']}"} for w in order_warnings
        )

    # ── 表格视图 ──
    table_view_name = view.get("table_view", None) if view else None
    if table_view_name and body.get("format") != "grid":
        where, joins, params = build_where(query_conditions, version_id)
        join_sql = "\n".join(joins)

        limit, offset = _clamp_pagination(body, diagnostics)
        params["limit"] = limit
        params["offset"] = offset

        # 只查 dbf_id，支持排序
        order_clause, order_joins = build_order_by(order_fields, version_id,
                                                    Params())
        # 合并 WHERE joins + ORDER joins
        all_joins_sql = join_sql
        if order_joins:
            all_joins_sql += "\n" + "\n".join(order_joins)
        id_sql = f"""
            SELECT cr.m_id
            FROM card_asset_data cr
            {all_joins_sql}
            WHERE {where}
            ORDER BY {order_clause}
            LIMIT %(limit)s OFFSET %(offset)s
        """

        conn = connect()
        try:
            _set_statement_timeout(conn)
            cur = conn.cursor()
            cur.execute(id_sql, params)
            dbf_ids = [r[0] for r in cur.fetchall()]

            count_sql = f"""
                SELECT COUNT(*)
                FROM card_asset_data cr
                {join_sql}
                WHERE {where}
            """
            count_params = {k: v for k, v in params.items()
                            if k not in ("limit", "offset")}
            cur.execute(count_sql, count_params)
            total = cur.fetchone()[0]
        finally:
            conn.close()

        # 查表格数据：优先 Python builder，fallback PG function
        rows: list[dict] = []
        if dbf_ids:
            from src.server.table_views import build as build_table_view

            conn = connect()
            try:
                _set_statement_timeout(conn)
                cur = conn.cursor()
                rows = build_table_view(table_view_name, cur, dbf_ids, version_id)
                if rows is not None:
                    # Python builder 返回的结果已按 dbf_ids 顺序
                    pass
                else:
                    # fallback: 调用 PG table function
                    table_sql = f"SELECT * FROM {table_view_name}(%(v_id)s, %(ids)s)"
                    cur.execute(table_sql, {"v_id": version_id, "ids": dbf_ids})
                    columns = [desc[0] for desc in cur.description]
                    fetched = [dict(zip(columns, row)) for row in cur.fetchall()]
                    id_order = {dbf_id: i for i, dbf_id in enumerate(dbf_ids)}
                    fetched.sort(key=lambda r: id_order.get(r.get("dbf_id"), 999999))
                    rows = fetched
            finally:
                conn.close()

        # ── 列变换 ──
        columns_config = _load_table_view_config(view.get("table_config", view_id))
        for col in columns_config:
            transform = col.get("transform")
            if transform == "text_diff":
                sources = col.get("diff_sources", [])
                if len(sources) == 2:
                    normal_key, golden_key = sources
                    for row in rows:
                        row[col["key"]] = diff_html_text(
                            row.get(normal_key), row.get(golden_key)
                        )
                        row.pop(normal_key, None)
                        row.pop(golden_key, None)

        return {
            "table": {
                "columns": columns_config,
                "rows": rows,
            },
            "total": total,
            "diagnostics": diagnostics,
        }

    # ── 瀑布流模式 ──
    where, joins, params = build_where(query_conditions, version_id)
    join_sql = "\n".join(joins)

    order_clause, order_joins = build_order_by(order_fields, version_id, Params())
    all_join_sql = join_sql + "\n" + "\n".join(order_joins) if order_joins else join_sql

    limit, offset = _clamp_pagination(body, diagnostics)
    params["limit"] = limit
    params["offset"] = offset

    # 卡牌类型名映射
    from src.server.infra.tag_enum import tag_enum
    type_map = {v[0]: k for k, v in tag_enum.values("s_cardTypeNames").items()}

    # 避免关联子查询（每条一行 PK lookup × 320 分区 = 极慢）
    sql = f"""
        SELECT cr.m_id, (cr.m_name)."zhCN" AS name
        FROM card_asset_data cr
        {all_join_sql}
        WHERE {where}
        ORDER BY {order_clause}
        LIMIT %(limit)s OFFSET %(offset)s
    """

    conn = connect()
    try:
        _set_statement_timeout(conn)
        cur = conn.cursor()
        cur.execute(sql, params)
        rows = cur.fetchall()

        # 总数
        count_sql = f"""
            SELECT COUNT(*)
            FROM card_asset_data cr
            {join_sql}
            WHERE {where}
        """
        count_params = {k: v for k, v in params.items()
                        if k not in ("limit", "offset")}
        cur.execute(count_sql, count_params)
        total = cur.fetchone()[0]

        # 批量查 cost (48) + card_type (202) — 避免每条一行 PK lookup
        dbf_ids = [r[0] for r in rows]
        cost_map: dict[int, int | None] = {}
        type_map_raw: dict[int, int | None] = {}
        hero_power_map: dict[int, int] = {}
        triple_map: dict[int, int] = {}
        if dbf_ids:
            cur.execute(
                "SELECT dbf_id, value FROM card_tag"
                " WHERE version_id = %s AND tag_id = 48 AND dbf_id = ANY(%s)",
                (version_id, dbf_ids),
            )
            cost_map = {r[0]: r[1] for r in cur.fetchall()}

            cur.execute(
                "SELECT dbf_id, value FROM card_tag"
                " WHERE version_id = %s AND tag_id = 202 AND dbf_id = ANY(%s)",
                (version_id, dbf_ids),
            )
            type_map_raw = {r[0]: r[1] for r in cur.fetchall()}

            # hero 视图 — 批量查英雄技能 (tag 380)
            if view and view.get("render") == "hero":
                cur.execute(
                    "SELECT dbf_id, value FROM card_tag"
                    " WHERE version_id = %s AND tag_id = 380 AND dbf_id = ANY(%s)",
                    (version_id, dbf_ids),
                )
                hero_power_map = {r[0]: r[1] for r in cur.fetchall()}

            # triple 视图 — 批量查三连卡 (tag 1429)
            if view and view.get("render") == "triple":
                cur.execute(
                    "SELECT dbf_id, value FROM card_tag"
                    " WHERE version_id = %s AND tag_id = 1429 AND dbf_id = ANY(%s)",
                    (version_id, dbf_ids),
                )
                triple_map = {r[0]: r[1] for r in cur.fetchall()}
    finally:
        conn.close()

    cards = [
        {
            "dbf_id": r[0],
            "name": r[1],
            "cost": cost_map.get(r[0]),
            "card_type": type_map.get(type_map_raw.get(r[0], -1), ""),
        }
        for r in rows
    ]

    if view and view.get("render") == "hero":
        for c in cards:
            hp_id = hero_power_map.get(c["dbf_id"])
            c["hero_power_dbf_id"] = hp_id if hp_id else None

    if view and view.get("render") == "triple":
        for c in cards:
            t_id = triple_map.get(c["dbf_id"])
            c["triple_dbf_id"] = t_id if t_id else None

    return {
        "cards": cards,
        "total": total,
        "diagnostics": diagnostics,
    }
