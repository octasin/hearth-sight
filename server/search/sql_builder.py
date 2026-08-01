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

from src.server.infra.composite_registry import composite_registry as _cr
from src.server.infra.set_registry import set_registry as _sr
from src.server.infra.tag_enum import tag_enum as _te
from src.server.infra.tag_registry import tag_registry as _tr
from src.server.search.condition import (
    CardAssetLocaleStringCondition,
    CardAssetNumberCondition,
    CardAssetStringCondition,
    CompositeLabelCondition,
    Condition,
    FulltextCondition,
    Groups,
    NumberAtom,
    SpecialClassesCondition,
    SpecialKeywordsCondition,
    SpecialPlainTextCondition,
    SpecialRaceCondition,
    SpecialRefKeywordsCondition,
    SpecialSetCondition,
    SpecialStandardCondition,
    SpecialWildCondition,
    StringAtom,
    TagBitfieldCondition,
    TagBooleanCondition,
    TagEnumCondition,
    TagNumberCondition,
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

    # 从内往外逐层包 EXISTS
    outer_ref = ref
    for step in reversed(resolve):
        tag_id = step["tag_id"]
        direction = step["direction"]
        alias = f"t{tag_id}"
        wrapper = (
            f"EXISTS (SELECT 1 FROM card_tag {alias} "
            f"WHERE cr.version_id = {alias}.version_id"
        )
        if direction == "forward":
            wrapper += f" AND {outer_ref.join_on(alias, 'dbf_id')}"
            outer_ref = Ref(alias, "value")
        else:
            wrapper += (
                f" AND {alias}.value = {outer_ref.alias}.{outer_ref.column}"
            )
            outer_ref = Ref(alias, "dbf_id")
        wrapper += f" AND {alias}.tag_id = {tag_id} AND {sql})"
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


def _composite_field(label: str) -> dict:
    """composite label → field 定义。首次加载时构建索引，之后 O(1)。"""
    idx = _composite_index()
    field = idx.get(label)
    if field is None:
        raise KeyError(f"composite {label!r} not found")
    return field


_composite_idx: dict[str, dict] | None = None


def _composite_index() -> dict[str, dict]:
    """惰性构建 composite label → field 索引。"""
    global _composite_idx
    if _composite_idx is None:
        _composite_idx = {
            f["label"]: f for f in _cr.data.get("fields", [])
        }
    assert _composite_idx is not None
    return _composite_idx


# ── handler ──────────────────────────────────────────────────────────


@register("fulltext")
def _build_fulltext(
    cond: FulltextCondition, params: Params, _ref: Ref,
) -> tuple[str, set[str]]:
    """跨名称/GUID/描述全文匹配。永远不带 resolve，ref 为默认 cr.m_id。"""
    value = cond["value"]
    like = params.bind(f"%{value}%")
    parts = [
        f'(cr.m_name)."zhCN" ILIKE %({like})s',
        f'(cr.m_name)."enUS" ILIKE %({like})s',
        f'(ct.plain_text)."zhCN" ILIKE %({like})s',
        f'(ct.plain_text)."enUS" ILIKE %({like})s',
        f"cr.m_noteminiguid ILIKE %({like})s",
    ]
    if value.isdigit() or (value.startswith("-") and value[1:].isdigit()):
        dbf = params.bind(int(value))
        parts.append(f"cr.m_id = %({dbf})s")
    return _join_or(parts), {"card_text"}


@register("tag_raw.number")
@register("tag.number")
def _build_tag_number(
    cond: TagNumberCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """tag 数值比较。`values` 外层 OR、内层 AND。ref 标识目标卡。"""
    tag_id = cond["tag_id"]
    alias = f"t{tag_id}"
    value_conds: list[str] = []
    for atom_group in cond["values"]:
        atom_sqls = [
            _number_atom_sql(atom, f"{alias}.value", params)
            for atom in atom_group
        ]
        value_conds.append(_join_and(atom_sqls))
    value_cond = _join_or(value_conds)
    exists = (
        f"EXISTS (SELECT 1 FROM card_tag {alias} "
        f"WHERE cr.version_id = {alias}.version_id "
        f"AND {ref.join_on(alias)} "
        f"AND {alias}.tag_id = {tag_id} "
        f"AND {value_cond})"
    )
    return exists, set()


@register("tag.enum")
def _build_tag_enum(
    cond: TagEnumCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """tag 枚举匹配。labels → 数值 → IN / NOT IN。"""
    tag_id = cond["tag_id"]
    alias = f"t{tag_id}"
    label_map = _enum_labels(tag_id)
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls: list[str] = []
        for atom in atom_group:
            vals = [label_map[l] for l in atom["labels"]]
            if not vals:
                raise RuntimeError(f"tag.{tag_id}: empty labels after translation")
            ps = [params.bind(v) for v in vals]
            in_clause = (
                f"{alias}.value IN ({', '.join(f'%({p})s' for p in ps)})"
            )
            if atom["negated"]:
                group_sqls.append(f"NOT ({in_clause})")
            else:
                group_sqls.append(in_clause)
        atom_sqls.append(_join_and(group_sqls))
    value_cond = _join_or(atom_sqls)
    exists = (
        f"EXISTS (SELECT 1 FROM card_tag {alias} "
        f"WHERE cr.version_id = {alias}.version_id "
        f"AND {ref.join_on(alias)} "
        f"AND {alias}.tag_id = {tag_id} "
        f"AND {value_cond})"
    )
    return exists, set()


@register("tag.bitfield")
def _build_tag_bitfield(
    cond: TagBitfieldCondition, _params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """tag 位域匹配。labels → bit 位 → 位检测。"""
    tag_id = cond["tag_id"]
    alias = f"t{tag_id}"
    bit_map = _bit_labels(tag_id)
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls: list[str] = []
        for atom in atom_group:
            bits = [bit_map[l] for l in atom["labels"]]
            if not bits:
                raise RuntimeError(f"tag.{tag_id}: empty bit labels after translation")
            target = "1" if not atom["negated"] else "0"
            group_sqls.extend(
                f"(({alias}.value >> {b}) & 1) = {target}"
                for b in bits
            )
        atom_sqls.append(_join_and(group_sqls))
    value_cond = _join_or(atom_sqls)
    exists = (
        f"EXISTS (SELECT 1 FROM card_tag {alias} "
        f"WHERE cr.version_id = {alias}.version_id "
        f"AND {ref.join_on(alias)} "
        f"AND {alias}.tag_id = {tag_id} "
        f"AND {value_cond})"
    )
    return exists, set()


@register("tag.boolean")
def _build_tag_boolean(
    cond: TagBooleanCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """tag 布尔值匹配。"""
    tag_id = cond["tag_id"]
    alias = f"t{tag_id}"
    val = 1 if cond["value"] else 0
    p = params.bind(val)
    exists = (
        f"EXISTS (SELECT 1 FROM card_tag {alias} "
        f"WHERE cr.version_id = {alias}.version_id "
        f"AND {ref.join_on(alias)} "
        f"AND {alias}.tag_id = {tag_id} "
        f"AND {alias}.value = %({p})s)"
    )
    return exists, set()


@register("card_asset.number")
def _build_card_asset_number(
    cond: CardAssetNumberCondition, params: Params, _ref: Ref,
) -> tuple[str, set[str]]:
    """直读 card_asset_data 列的数值比较。"""
    col = f"cr.{cond['db_column']}"
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls = [
            _number_atom_sql(atom, col, params)
            for atom in atom_group
        ]
        atom_sqls.append(_join_and(group_sqls))
    return _join_or(atom_sqls), set()


@register("card_asset.string")
def _build_card_asset_string(
    cond: CardAssetStringCondition, params: Params, _ref: Ref,
) -> tuple[str, set[str]]:
    """直读 card_asset_data 列的字符串匹配。"""
    col = f"cr.{cond['db_column']}"
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls = [
            _string_atom(atom, col, params)
            for atom in atom_group
        ]
        atom_sqls.append(_join_and(group_sqls))
    return _join_or(atom_sqls), set()


@register("card_asset.locale_string")
def _build_card_asset_locale_string(
    cond: CardAssetLocaleStringCondition, params: Params, _ref: Ref,
) -> tuple[str, set[str]]:
    """直读 card_asset_data locale_string 列的字符串匹配。"""
    locale = cond.get("locale")
    locales = ["zhCN", "enUS"] if locale is None else [_locale_col(locale)]
    col_prefix = f"cr.{cond['db_column']}"
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls: list[str] = []
        for atom in atom_group:
            parts = [
                _string_match(atom["format"], atom["value"], f'({col_prefix})."{loc}"', params)
                for loc in locales
            ]
            locale_sql = _join_or(parts)
            if atom["negated"]:
                locale_sql = f"NOT ({locale_sql})"
            group_sqls.append(locale_sql)
        atom_sqls.append(_join_and(group_sqls))
    return _join_or(atom_sqls), set()


@register("composite.label")
def _build_composite_label(
    cond: CompositeLabelCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """合成字段 label 匹配。sources 间 OR，negated → 外层 NOT。"""
    field = _composite_field(cond["composite"])
    field_type = field["type"]
    sources = field["sources"]
    fallback = field.get("fallback")
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls: list[str] = []
        for atom in atom_group:
            labels = atom["labels"]
            negated = atom["negated"]

            # fallback 标签：所有 source 均为空
            if fallback and fallback in labels:
                not_exists: list[str] = []
                for src in sources:
                    tag_id = src["id"]
                    alias = f"tfb{tag_id}"
                    not_exists.append(
                        f"NOT EXISTS (SELECT 1 FROM card_tag {alias} "
                        f"WHERE cr.version_id = {alias}.version_id "
                        f"AND {ref.join_on(alias)} "
                        f"AND {alias}.tag_id = {tag_id} "
                        f"AND {alias}.value > 0)"
                    )
                cond_sql = _join_and(not_exists)
                if negated:
                    cond_sql = f"NOT ({cond_sql})"
                group_sqls.append(cond_sql)
            else:
                source_sqls: list[str] = []
                for src in sources:
                    exists_sql = _source_exists(src, field_type, labels, params, ref)
                    if exists_sql:
                        source_sqls.append(exists_sql)
                if not source_sqls:
                    source_sqls.append("FALSE")
                src_cond = _join_or(source_sqls)
                if negated:
                    src_cond = f"NOT ({src_cond})"
                group_sqls.append(src_cond)
        atom_sqls.append(_join_and(group_sqls))
    return _join_or(atom_sqls), set()


def _source_exists(
    src: dict, field_type: str, labels: list[str], params: Params, ref: Ref,
) -> str | None:
    """单个 composite source → EXISTS 子句，无匹配返回 None。"""
    tag_id = src["id"]
    alias = f"t{tag_id}"
    if field_type == "label_set":
        if src.get("name") not in labels:
            return None
        p = params.bind(1)
        return (
            f"EXISTS (SELECT 1 FROM card_tag {alias} "
            f"WHERE cr.version_id = {alias}.version_id "
            f"AND {ref.join_on(alias)} "
            f"AND {alias}.tag_id = {tag_id} "
            f"AND {alias}.value = %({p})s)"
        )
    # enum_set
    enum_map = _enum_labels(tag_id)
    vals = [enum_map[l] for l in labels if l in enum_map]
    if not vals:
        return None
    ps = [params.bind(v) for v in vals]
    return (
        f"EXISTS (SELECT 1 FROM card_tag {alias} "
        f"WHERE cr.version_id = {alias}.version_id "
        f"AND {ref.join_on(alias)} "
        f"AND {alias}.tag_id = {tag_id} "
        f"AND {alias}.value IN ({', '.join(f'%({p})s' for p in ps)})"
        f")"
    )


def _set_exists(value: bool, column: str, params: Params) -> tuple[str, set[str]]:
    """standard/wild 共有逻辑：标准/狂 set_id 的 EXISTS / NOT EXISTS。"""
    sets = [d["set_id"] for d in _sr.all() if d.get(column)]
    ps = [params.bind(s) for s in sets]
    exists = (
        f"EXISTS (SELECT 1 FROM card_set cs "
        f"WHERE cr.version_id = cs.version_id "
        f"AND cr.m_id = cs.dbf_id "
        f"AND cs.set_id IN ({', '.join(f'%({p})s' for p in ps)})"
        f")"
    )
    if not value:
        exists = f"NOT {exists}"
    return exists, set()


def _find_tags_by_name(labels: list[str]) -> list[int]:
    """标签名集合 → 匹配的 tag_id 列表。"""
    matched: list[int] = []
    label_set = {l.lower() for l in labels}
    for tid_str, tag in _tr.data.get("tags", {}).items():
        name = (tag.get("name") or "").lower()
        kw = (tag.get("keyword_name") or "").lower()
        if name in label_set or kw in label_set:
            matched.append(int(tid_str))
        elif any(a.lower() in label_set for a in tag.get("aliases", [])):
            if tag.get("keyword_name"):
                matched.append(int(tid_str))
    return matched


def _keyword_exists(
    cond: SpecialKeywordsCondition | SpecialRefKeywordsCondition,
    flag: str, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """keywords / ref_keywords 共有逻辑。"""
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls: list[str] = []
        for atom in atom_group:
            labels = atom["labels"]
            negated = atom["negated"]
            matched_ids = _find_tags_by_name(labels)
            source_sqls: list[str] = []
            for tid in matched_ids:
                alias = f"t{tid}"
                p = params.bind(1)
                source_sqls.append(
                    f"EXISTS (SELECT 1 FROM card_tag {alias} "
                    f"WHERE cr.version_id = {alias}.version_id "
                    f"AND {ref.join_on(alias)} "
                    f"AND {alias}.tag_id = {tid} "
                    f"AND {alias}.value = %({p})s "
                    f"AND {alias}.{flag} = true)"
                )
            if not source_sqls:
                source_sqls.append("FALSE")
            src_cond = _join_or(source_sqls)
            if negated:
                src_cond = f"NOT ({src_cond})"
            group_sqls.append(src_cond)
        atom_sqls.append(_join_and(group_sqls))
    return _join_or(atom_sqls), set()


@register("special.classes")
def _build_special_classes(
    cond: SpecialClassesCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """职业匹配：单职业(tag 199 enum) OR 多职业(tag 476 bit)。"""
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls: list[str] = []
        for atom in atom_group:
            labels = atom["labels"]
            negated = atom["negated"]
            class_sqls: list[str] = []
            for label in labels:
                cls_sql = _class_match(label, params, ref)
                if cls_sql:
                    class_sqls.append(cls_sql)
            if not class_sqls:
                class_sqls.append("FALSE")
            cls_cond = _join_or(class_sqls)
            if negated:
                cls_cond = f"NOT ({cls_cond})"
            group_sqls.append(cls_cond)
        atom_sqls.append(_join_and(group_sqls))
    return _join_or(atom_sqls), set()


def _class_match(label: str, params: Params, ref: Ref) -> str | None:
    """单个职业名 → SQL 片段：单职业(tag 199 enum) OR 多职业(tag 476 bit)。"""
    vals = _te.get_value("s_classNames", label)
    if not vals:
        return None
    val = vals[0]

    bit = val - 1
    p_val = params.bind(val)
    single = (
        f"EXISTS (SELECT 1 FROM card_tag t199 "
        f"WHERE cr.version_id = t199.version_id "
        f"AND {ref.join_on('t199')} "
        f"AND t199.tag_id = 199 "
        f"AND t199.value = %({p_val})s)"
    )
    multi = (
        f"EXISTS (SELECT 1 FROM card_tag t476 "
        f"WHERE cr.version_id = t476.version_id "
        f"AND {ref.join_on('t476')} "
        f"AND t476.tag_id = 476 "
        f"AND ((t476.value >> {bit}) & 1) = 1)"
    )
    return _join_or([single, multi])


@register("special.race")
def _build_special_race(
    cond: SpecialRaceCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """种族匹配：主种族(tag 200 enum) OR 布尔种族 tag(=1)。"""
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls: list[str] = []
        for atom in atom_group:
            labels = atom["labels"]
            negated = atom["negated"]
            race_sqls: list[str] = []
            for label in labels:
                r_sql = _race_match(label, params, ref)
                if r_sql:
                    race_sqls.append(r_sql)
            if not race_sqls:
                race_sqls.append("FALSE")
            race_cond = _join_or(race_sqls)
            if negated:
                race_cond = f"NOT ({race_cond})"
            group_sqls.append(race_cond)
        atom_sqls.append(_join_and(group_sqls))
    return _join_or(atom_sqls), set()


def _race_match(label: str, params: Params, ref: Ref) -> str | None:
    """单个种族名 → SQL 片段。主种族 tag 200 OR 布尔种族 tag。"""
    vals = _te.get_value("s_raceNames", label)
    if not vals:
        return None
    val = vals[0]
    p_val = params.bind(val)
    primary = (
        f"EXISTS (SELECT 1 FROM card_tag t200 "
        f"WHERE cr.version_id = t200.version_id "
        f"AND {ref.join_on('t200')} "
        f"AND t200.tag_id = 200 "
        f"AND t200.value = %({p_val})s)"
    )
    bool_tag = _find_race_bool_tag(val)
    if bool_tag is None:
        return primary
    alias = f"t{bool_tag}"
    p_one = params.bind(1)
    secondary = (
        f"EXISTS (SELECT 1 FROM card_tag {alias} "
        f"WHERE cr.version_id = {alias}.version_id "
        f"AND {ref.join_on(alias)} "
        f"AND {alias}.tag_id = {bool_tag} "
        f"AND {alias}.value = %({p_one})s)"
    )
    return _join_or([primary, secondary])


def _find_race_bool_tag(race_enum_value: int) -> int | None:
    """race_enum_value（TAG_RACE）→ 对应的布尔种族 tag_id。不存在返回 None。"""
    for tid_str, tag in _tr.data.get("tags", {}).items():
        if tag.get("race_id") == race_enum_value:
            return int(tid_str)
    return None


@register("special.keywords")
def _build_special_keywords(
    cond: SpecialKeywordsCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """关键字匹配：标签名 → tag_id → EXISTS(AND is_power_keyword=true)。"""
    return _keyword_exists(cond, "is_power_keyword", params, ref)


@register("special.ref_keywords")
def _build_special_ref_keywords(
    cond: SpecialRefKeywordsCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """引用关键字匹配：同 keywords，AND is_reference=true。"""
    return _keyword_exists(cond, "is_reference", params, ref)


@register("special.set")
def _build_special_set(
    cond: SpecialSetCondition, params: Params, _ref: Ref,
) -> tuple[str, set[str]]:
    """系列匹配。set 名 → set_id → card_set EXISTS。"""
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls: list[str] = []
        for atom in atom_group:
            labels = atom["labels"]
            negated = atom["negated"]
            set_ids: list[int] = []
            for label in labels:
                sid = _sr.find_by_name(label)
                if sid is not None:
                    set_ids.append(sid)
            if not set_ids:
                group_sqls.append("FALSE" if not negated else "TRUE")
            else:
                ps = [params.bind(s) for s in set_ids]
                exists = (
                    f"EXISTS (SELECT 1 FROM card_set cs "
                    f"WHERE cr.version_id = cs.version_id "
                    f"AND cr.m_id = cs.dbf_id "
                    f"AND cs.set_id IN ({', '.join(f'%({p})s' for p in ps)})"
                    f")"
                )
                if negated:
                    exists = f"NOT {exists}"
                group_sqls.append(exists)
        atom_sqls.append(_join_and(group_sqls))
    return _join_or(atom_sqls), set()


@register("special.standard")
def _build_special_standard(
    cond: SpecialStandardCondition, params: Params, _ref: Ref,
) -> tuple[str, set[str]]:
    """标模式卡牌。"""
    return _set_exists(cond["value"], "is_standard", params)


@register("special.wild")
def _build_special_wild(
    cond: SpecialWildCondition, params: Params, _ref: Ref,
) -> tuple[str, set[str]]:
    """狂模式卡牌。"""
    return _set_exists(cond["value"], "is_wild", params)


@register("special.plain_text")
def _build_special_plain_text(
    cond: SpecialPlainTextCondition, params: Params, _ref: Ref,
) -> tuple[str, set[str]]:
    """描述文本匹配。同 card_asset.locale_string，读 ct.plain_text。需要 JOIN card_text。"""
    locale = cond.get("locale")
    locales = ["zhCN", "enUS"] if locale is None else [_locale_col(locale)]
    atom_sqls: list[str] = []
    for atom_group in cond["values"]:
        group_sqls: list[str] = []
        for atom in atom_group:
            parts = [
                _string_match(atom["format"], atom["value"], f'(ct.plain_text)."{loc}"', params)
                for loc in locales
            ]
            locale_sql = _join_or(parts)
            if atom["negated"]:
                locale_sql = f"NOT ({locale_sql})"
            group_sqls.append(locale_sql)
        atom_sqls.append(_join_and(group_sqls))
    return _join_or(atom_sqls), {"card_text"}


_LOCALE_NORMALIZE = {
    "zhcn": "zhCN", "enus": "enUS", "dede": "deDE", "eses": "esES",
    "frfr": "frFR", "itit": "itIT", "jajp": "jaJP", "koko": "koKR",
    "plpl": "plPL", "ptbr": "ptBR", "ruru": "ruRU", "thth": "thTH",
    "zhtw": "zhTW",
}


def _locale_col(loc: str) -> str:
    """normalize parser 的 locale 后缀 → PG locale_text 列名。"""
    return _LOCALE_NORMALIZE.get(loc.lower(), loc)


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
        return f'(cr.{resolved.db_column})."zhCN" {direction} NULLS LAST', []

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
        return f'(ct.plain_text)."zhCN" {direction} NULLS LAST', [
            "LEFT JOIN card_text ct ON cr.version_id = ct.version_id "
            "AND cr.m_id = ct.dbf_id",
        ]

    # ── 系列 — 按 release_order → set_id（同 release_order 按 set_id 分簇）──
    if ct == "special.set":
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
        field_def = None
        for f in _cr.data.get("fields", []):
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

    # fallback — 不应到达
    return f"cr.m_id {direction}", []


def _join_and(sqls: list[str]) -> str:
    if len(sqls) == 1:
        return sqls[0]
    return "(" + " AND ".join(sqls) + ")"


def _join_or(sqls: list[str]) -> str:
    if len(sqls) == 1:
        return sqls[0]
    return "(" + " OR ".join(sqls) + ")"
