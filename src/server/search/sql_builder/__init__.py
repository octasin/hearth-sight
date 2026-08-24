"""SQL WHERE clause builder — structured conditions → parameterized SQL.

输入为 parser 产出的 `groups`（`list[list[Condition]]`，内层 AND、外层 OR），
输出 `(where_clause, join_clauses, params)`。where_clause 不含 WHERE 关键字，
join_clauses 是 handler 声明需要的 JOIN 子句列表。base 条件
`cr.version_id = %(version_id)s` 恒存在。空 groups 只有 version 条件。

Condition 的 `type` 是完整左值标识（如 `"tag.number"`、`"tag.enum"`、
`"card_asset.locale_string"`、`"fulltext"`），直接作为 handler 注册 key。

类型合法性检测在 parser 完成，builder 只负责翻译与 SQL 生成。
枚举/位域翻译直接查 infra 单例 tag_registry → tag_enum（O(1) 内存查询）。

resolve（`->` / `<-` 跳转）在 ``_build_condition`` 层处理：
逐层包 EXISTS，handler 通过 ``Ref`` 感知"当前查哪张卡"，
不感知 resolve 链。

Condition 结构见 `specs/web/search/condition.md`，SQL 规则见
`specs/web/search/sql_builder.md`。所有用户值走 psycopg2 `%(name)s` 参数绑定。
"""

from __future__ import annotations

from typing import Any, Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from src.server.search.parser import OrderField

from src.server.infra.tag_registry import tag_registry as _tr
from src.server.infra.tag_enum import tag_enum as _te
from src.server.search.condition import (
    Condition,
    Groups,
    NumberAtom,
    StringAtom,
)

# ── Params ───────────────────────────────────────────────────────────


class Params:
    """参数绑定器 — 一个查询一个实例，结束时销毁。

    ``bind(value)`` 返回全局唯一参数名；相同 value 复用同名，O(1) 查找。
    """

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._by_value: dict[Any, str] = {}
        self._count = 0

    def bind(self, value: Any) -> str:
        name = self._by_value.get(value)
        if name is not None:
            return name
        self._count += 1
        name = f"p_{self._count}"
        self._data[name] = value
        self._by_value[value] = name
        return name

    def as_dict(self) -> dict[str, Any]:
        return dict(self._data)

    def __len__(self) -> int:
        return self._count


# ── Ref ──────────────────────────────────────────────────────────────


class Ref:
    """card 关联引用 — handler 查"哪张卡"从这里取。

    默认 ``cr.m_id``（主表当前卡）。resolve 跳转后指向中间 tag 表的
    ``value`` 或 ``dbf_id`` 列。
    """

    def __init__(self, alias: str = "cr", column: str = "m_id") -> None:
        self.alias = alias
        self.column = column

    @property
    def is_default(self) -> bool:
        """是否指向主表当前卡（cr.m_id）——非默认即处于跳转链内。"""
        return self.alias == "cr" and self.column == "m_id"

    def join_on(self, other_alias: str, other_column: str = "dbf_id") -> str:
        return f"{self.alias}.{self.column} = {other_alias}.{other_column}"


# ── 注册器 ────────────────────────────────────────────────────────────

Handler = Callable[[Any, Params, Ref], tuple[str, set[str]]]

_handlers: dict[str, Handler] = {}


def register(key: str) -> Callable:
    """handler 注册装饰器。key = Condition 的 `type`（完整左值标识）。"""
    def deco(fn: Handler) -> Handler:
        _handlers[key] = fn
        return fn
    return deco


def _lookup(cond: Condition) -> Handler:
    """cond → handler。按 `cond["type"]` dispatch。"""
    key = cond["type"]
    handler = _handlers.get(key)
    if handler is None:
        raise NotImplementedError(f"no handler for {key!r}")
    return handler


# ── 顶层 ────────────────────────────────────────────────────────────

_JOIN_CLAUSES = {
    "card_text": (
        "LEFT JOIN card_text ct "
        "ON cr.version_id = ct.version_id AND cr.m_id = ct.dbf_id"
    ),
}


def build_where(
    groups: Groups,
    version_id: int,
) -> tuple[str, list[str], dict[str, Any]]:
    """→ (where_clause, join_clauses, params_dict)。"""
    params = Params()
    group_sqls: list[str] = []
    joins: set[str] = set()

    for group in groups:
        cond_sqls: list[str] = []
        for cond in group:
            sql, need = _build_condition(cond, params)
            joins.update(need)
            if sql:
                cond_sqls.append(sql)
        if cond_sqls:
            group_sqls.append(_join_and(cond_sqls))

    if group_sqls:
        where = _join_and([
            "cr.version_id = %(version_id)s",
            _join_or(group_sqls),
        ])
    else:
        where = "cr.version_id = %(version_id)s"
    result = params.as_dict()
    result["version_id"] = version_id
    return where, [_JOIN_CLAUSES[j] for j in sorted(joins)], result


def _build_condition(
    cond: Condition,
    params: Params,
    ref: Ref | None = None,
) -> tuple[str, set[str]]:
    """单 condition → (SQL 片段, 需要的 JOIN 标识)。

    resolve 链在这里统一处理：先算目标 ref → handler 生成 → 逐层包 EXISTS。
    """
    if ref is None:
        ref = Ref()
    resolve: list[dict] = cond.get("resolve", [])
    if not resolve:
        return _lookup(cond)(cond, params, ref)

    # 计算最内层 ref
    inner_ref = ref
    for step in resolve:
        alias = f"t{step['tag_id']}"
        if step["direction"] == "forward":
            inner_ref = Ref(alias, "value")
        else:
            inner_ref = Ref(alias, "dbf_id")

    sql, joins = _lookup(cond)(cond, params, inner_ref)

    # 逐层包 EXISTS：resolve[0]（最左段边）贴当前卡为最外层，向内逐层。
    # 每段边的 ON 连到"上一段走完所处的位置"（parent ref）——内层子查询
    # 纵向引用外层别名合法，反序引用（外层连内层别名）是作用域错误。
    parent_refs = [ref]
    for step in resolve[:-1]:
        parent_refs.append(Ref(
            f"t{step['tag_id']}",
            "value" if step["direction"] == "forward" else "dbf_id",
        ))
    for step, parent in zip(reversed(resolve), reversed(parent_refs)):
        tag_id = step["tag_id"]
        alias = f"t{tag_id}"
        if step["direction"] == "forward":
            on = parent.join_on(alias, "dbf_id")
        else:
            on = f"{alias}.value = {parent.alias}.{parent.column}"
        wrapper = (
            f"EXISTS (SELECT 1 FROM card_tag {alias} "
            f"WHERE cr.version_id = {alias}.version_id"
            f" AND {on}"
            f" AND {alias}.tag_id = {tag_id} AND {sql})"
        )
        sql = wrapper

    return sql, joins


# ── 翻译辅助 ────────────────────────────────────────────────────────


def _variant(tag_id: int, key: str) -> str:
    """tag_id → variant 名。key = "enum_ref" | "bit_enum"。"""
    return _tr.data["tags"][str(tag_id)][key]


def _enum_labels(tag_id: int) -> dict[str, int]:
    """tag_id → {label_zhCN: value}。"""
    variant = _variant(tag_id, "enum_ref")
    return {lbl: vals[0] for lbl, vals in _te.values(variant).items()}


def _bit_labels(tag_id: int) -> dict[str, int]:
    """tag_id → {label_zhCN: bit_index}。bit_index = enum_value - 1。"""
    variant = _variant(tag_id, "bit_enum")
    return {lbl: vals[0] - 1 for lbl, vals in _te.values(variant).items()}


# ── 辅助 ────────────────────────────────────────────────────────────


def _number_atom_sql(atom: NumberAtom, col: str, params: Params) -> str:
    """NumberAtom → SQL 片段。`col` 是比较的目标列。"""
    op = atom["op"]
    negated = atom["negated"]
    if op == "in":
        return _in_sql(atom["values"], negated, col, params)
    if op == "between":
        low = params.bind(atom["low"])
        high = params.bind(atom["high"])
        sql = f"{col} BETWEEN %({low})s AND %({high})s"
        return f"NOT ({sql})" if negated else sql
    # gt / gte / lt / lte
    if negated:
        op = _OP_FLIP[op]
    p = params.bind(atom["value"])
    return f"{col} {_SQL_OP[op]} %({p})s"


def _in_sql(values: list, negated: bool, col: str, params: Params) -> str:
    """in atom → SQL。None（null）从 IN 列表剥离，单独 IS [NOT] NULL。"""
    has_null = None in values
    nums = [v for v in values if v is not None]
    clauses: list[str] = []
    if nums:
        ps = [params.bind(v) for v in nums]
        in_clause = f"{col} IN ({', '.join(f'%({p})s' for p in ps)})"
        clauses.append(f"NOT ({in_clause})" if negated else in_clause)
    if has_null:
        clauses.append(f"{col} IS NOT NULL" if negated else f"{col} IS NULL")
    return _join_or(clauses) if not negated else _join_and(clauses)


def _string_atom(atom: StringAtom, col: str, params: Params) -> str:
    """StringAtom → SQL 片段（单列，含 negated）。"""
    fmt = atom["format"]
    negated = atom["negated"]
    value = atom["value"]
    p = params.bind(f"%{value}%" if fmt == "substring" else value)
    if negated:
        ops = {"substring": "NOT ILIKE", "exact": "!=", "regex": "!~"}
    else:
        ops = {"substring": "ILIKE", "exact": "=", "regex": "~"}
    return f"{col} {ops[fmt]} %({p})s"


def _string_match(fmt: str, value: str, col: str, params: Params) -> str:
    """StringAtom 无 negated 的单列匹配（locale 展开用）。"""
    p = params.bind(f"%{value}%" if fmt == "substring" else value)
    ops = {"substring": "ILIKE", "exact": "=", "regex": "~"}
    return f"{col} {ops[fmt]} %({p})s"


_OP_FLIP = {"gt": "lte", "gte": "lt", "lt": "gte", "lte": "gt"}
_SQL_OP = {"gt": ">", "gte": ">=", "lt": "<", "lte": "<="}


_LOCALE_NORMALIZE = {
    "zhcn": "zhCN", "enus": "enUS", "dede": "deDE", "eses": "esES",
    "frfr": "frFR", "itit": "itIT", "jajp": "jaJP", "koko": "koKR",
    "plpl": "plPL", "ptbr": "ptBR", "ruru": "ruRU", "thth": "thTH",
    "zhtw": "zhTW",
}


def _locale_col(loc: str) -> str:
    """normalize parser 的 locale 后缀 → PG locale_text 列名。"""
    return _LOCALE_NORMALIZE.get(loc.lower(), loc)


def _join_and(sqls: list[str]) -> str:
    if len(sqls) == 1:
        return sqls[0]
    return "(" + " AND ".join(sqls) + ")"


def _join_or(sqls: list[str]) -> str:
    if len(sqls) == 1:
        return sqls[0]
    return "(" + " OR ".join(sqls) + ")"


# ── ORDER BY ────────────────────────────────────────────────────────────


def build_order_by(
    order_fields: list[OrderField],
    version_id: int,
    params: Params,
) -> tuple[str, list[str]]:
    """→ (order_clause, extra_join_sqls)。

    order_clause 不含 ORDER BY 关键字，可直接拼入 SQL。
    extra_join_sqls 是需要加到 FROM 子句的 LEFT JOIN 片段。
    """
    if not order_fields:
        return "cr.m_id", []

    exprs: list[str] = []
    all_joins: list[str] = []

    for of in order_fields:
        expr, joins = _order_expr(of.resolved, of.desc, version_id, params)
        exprs.append(expr)
        all_joins.extend(joins)

    # dbf_id 兜底 — 保证排序幂等（如已含则跳过）
    if not any("cr.m_id" in e.lower() for e in exprs):
        exprs.append("cr.m_id ASC")

    # 去重 — 同字段重复添加会产重复 JOIN 别名 → PG 报错
    seen: set[str] = set()
    unique_joins: list[str] = []
    for j in all_joins:
        if j not in seen:
            seen.add(j)
            unique_joins.append(j)

    return ", ".join(exprs), unique_joins


def _order_expr(
    resolved: Any, desc: bool, _version_id: int, params: Params,
) -> tuple[str, list[str]]:
    """单个 OrderField → ("expr1[, expr2]", [额外 JOIN])。

    对于 special.set / special.race，表达式含两层排序以处理 tie。
    """
    direction = "DESC" if desc else "ASC"
    ct: str = resolved.cond_type

    # ── card_asset 列 ──
    if ct == "card_asset.number":
        return f"cr.{resolved.db_column} {direction} NULLS LAST", []
    if ct == "card_asset.string":
        return f"cr.{resolved.db_column} {direction} NULLS LAST", []
    if ct == "card_asset.locale_string":
        return f"(cr.{resolved.db_column} ->> 'zhCN') {direction} NULLS LAST", []

    # ── tag 值（number / enum / boolean / tag_raw）──
    if ct in ("tag.number", "tag_raw.number", "tag.enum", "tag.boolean"):
        alias = f"ot_{resolved.tag_id}"
        join = (
            f"LEFT JOIN card_tag {alias} ON cr.version_id = {alias}.version_id "
            f"AND cr.m_id = {alias}.dbf_id "
            f"AND {alias}.tag_id = {resolved.tag_id}"
        )
        return f"{alias}.value {direction} NULLS LAST", [join]

    # ── 描述文本 ──
    if ct == "special.plain_text":
        return f"ct.plain_text ->> 'zhCN' {direction} NULLS LAST", [
            "LEFT JOIN card_text ct ON cr.version_id = ct.version_id "
            "AND cr.m_id = ct.dbf_id",
        ]

    # ── 系列 — 按 release_order → set_id（同 release_order 按 set_id 分簇）──
    if ct == "special.set":
        from src.server.infra.set_registry import set_registry as _sr_order
        cs = "cs_ord"
        sr = "sr_ord"
        joins = [
            f"LEFT JOIN card_set {cs} ON cr.version_id = {cs}.version_id "
            f"AND cr.m_id = {cs}.dbf_id",
            f"LEFT JOIN set_registry {sr} ON {cs}.set_id = {sr}.set_id",
        ]
        return (
            f"{sr}.release_order {direction} NULLS LAST, "
            f"{cs}.set_id {direction}"
        ), joins

    # ── 合成字段 label_set — 按拼接后的文本排序（聚类用）──
    if ct == "composite.label":
        from src.server.infra.composite_registry import composite_registry as _cr_order
        field_def = None
        for f in _cr_order.data.get("fields", []):
            if f.get("label") == resolved.composite_label:
                field_def = f
                break
        if field_def:
            field_type = field_def.get("type")
            sources = field_def.get("sources", [])
            joins: list[str] = []
            for src in sources:
                tid = src["id"]
                alias = f"os_{tid}"
                joins.append(
                    f"LEFT JOIN card_tag {alias} ON cr.version_id = {alias}.version_id "
                    f"AND cr.m_id = {alias}.dbf_id "
                    f"AND {alias}.tag_id = {tid}"
                )

            if field_type == "label_set":
                fallback = field_def.get("fallback")
                cases = [
                    f"CASE WHEN COALESCE(os_{src['id']}.value, 0) > 0 THEN '{src.get('name', '')}' END"
                    for src in sources
                ]
                expr = f"CONCAT_WS(E'\\n', {', '.join(cases)})"
                if fallback:
                    expr = f"COALESCE(NULLIF({expr}, ''), '{fallback}')"
                return f"{expr} {direction} NULLS LAST", joins

            if field_type == "enum_set":
                vals = [f"COALESCE(os_{src['id']}.value, 0)" for src in sources]
                return f"CONCAT({', '.join(vals)}) {direction} NULLS LAST", joins

        return f"cr.m_id {direction}", []

    # ── 种族 — 按 sort_order → race_id（同 sort_order 按 race_id 分簇）──
    if ct == "special.race":
        t200 = "ot_200"
        cr_alias = "cr_ord"
        joins = [
            f"LEFT JOIN card_tag {t200} ON cr.version_id = {t200}.version_id "
            f"AND cr.m_id = {t200}.dbf_id "
            f"AND {t200}.tag_id = 200",
            f"LEFT JOIN card_race {cr_alias} ON {t200}.value = {cr_alias}.race_id",
        ]
        return (
            f"{cr_alias}.sort_order {direction} NULLS LAST, "
            f"{cr_alias}.race_id {direction}"
        ), joins

    # ── 酒馆·种族绑定 — 游戏序（sort_order 数组，中立=空数组排最前）──
    if ct == "special.bacon_race_pool":
        lat = "lat_pool"
        joins = [
            f"LEFT JOIN LATERAL ("
            f"SELECT array_agg(COALESCE(cr_p.sort_order, 999) "
            f"ORDER BY COALESCE(cr_p.sort_order, 999), cr_p.race_id) AS ord_arr, "
            f"array_agg(cr_p.race_id "
            f"ORDER BY COALESCE(cr_p.sort_order, 999), cr_p.race_id) AS id_arr "
            f"FROM card_tag ct_p "
            f"JOIN bacon_subset_race bsr_p ON bsr_p.subset_tag_id = ct_p.tag_id "
            f"LEFT JOIN card_race cr_p ON cr_p.race_id = bsr_p.race_id "
            f"WHERE ct_p.version_id = cr.version_id AND ct_p.dbf_id = cr.m_id "
            f"AND ct_p.value > 0"
            f") {lat} ON true",
        ]
        return (
            f"COALESCE({lat}.ord_arr, ARRAY[]::int[]) {direction}, "
            f"COALESCE({lat}.id_arr, ARRAY[]::int[]) {direction}"
        ), joins

    # ── 酒馆·禁用种族 — 游戏序（值即 race_id；无禁用=空数组排最前）──
    if ct == "special.banned_bacon_race_pool":
        lat = "lat_ban"
        joins = [
            f"LEFT JOIN LATERAL ("
            f"SELECT array_agg(COALESCE(cr_b.sort_order, 999) "
            f"ORDER BY COALESCE(cr_b.sort_order, 999), cr_b.race_id) AS ord_arr, "
            f"array_agg(cr_b.race_id "
            f"ORDER BY COALESCE(cr_b.sort_order, 999), cr_b.race_id) AS id_arr "
            f"FROM card_tag ct_b "
            f"LEFT JOIN card_race cr_b ON cr_b.race_id = ct_b.value "
            f"WHERE ct_b.version_id = cr.version_id AND ct_b.dbf_id = cr.m_id "
            f"AND ct_b.tag_id IN (2703, 3131, 3132, 3133) AND ct_b.value > 0"
            f") {lat} ON true",
        ]
        return (
            f"COALESCE({lat}.ord_arr, ARRAY[]::int[]) {direction}, "
            f"COALESCE({lat}.id_arr, ARRAY[]::int[]) {direction}"
        ), joins

    # fallback — 不应到达
    return f"cr.m_id {direction}", []


# ── 导入 handler 子模块（触发注册）──────────────────────────────────────

from src.server.search.sql_builder import _tag as _tag    # noqa: E402, F811
from src.server.search.sql_builder import _asset as _asset  # noqa: E402
from src.server.search.sql_builder import _special as _special  # noqa: E402
