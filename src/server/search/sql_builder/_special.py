"""Special + composite SQL handlers — classes, race, keywords, set, standard, wild, plain_text, composite."""

from __future__ import annotations

from src.server.infra.composite_registry import composite_registry as _cr
from src.server.infra.set_registry import set_registry as _sr
from src.server.infra.tag_enum import tag_enum as _te
from src.server.infra.tag_registry import tag_registry as _tr
from src.server.search.condition import (
    CompositeLabelCondition,
    SpecialClassesCondition,
    SpecialKeywordsCondition,
    SpecialPlainTextCondition,
    SpecialRaceCondition,
    SpecialRefKeywordsCondition,
    SpecialSetCondition,
    SpecialStandardCondition,
    SpecialWildCondition,
)
from src.server.search.sql_builder import (
    Params,
    Ref,
    _enum_labels,
    _join_and,
    _join_or,
    _locale_col,
    _string_match,
    register,
)


# ── composite ──────────────────────────────────────────────────────────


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


# ── standard / wild ─────────────────────────────────────────────────────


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


# ── keywords ────────────────────────────────────────────────────────────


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
    column: str, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """keywords / ref_keywords 共有逻辑。column 是物化真值表列（value / ref_value）。"""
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
                source_sqls.append(
                    f"EXISTS (SELECT 1 FROM card_tag {alias} "
                    f"WHERE cr.version_id = {alias}.version_id "
                    f"AND {ref.join_on(alias)} "
                    f"AND {alias}.tag_id = {tid} "
                    f"AND {alias}.{column} > 0)"
                )
            if not source_sqls:
                source_sqls.append("FALSE")
            src_cond = _join_or(source_sqls)
            if negated:
                src_cond = f"NOT ({src_cond})"
            group_sqls.append(src_cond)
        atom_sqls.append(_join_and(group_sqls))
    return _join_or(atom_sqls), set()


@register("special.keywords")
def _build_special_keywords(
    cond: SpecialKeywordsCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """关键字匹配：标签名 → tag_id → EXISTS(value > 0)——同 has_tag，
    GetTag 真值表物化列（value 可 >1，仅排除 0；蕴含 NOT r OR pk）。"""
    return _keyword_exists(cond, "value", params, ref)


@register("special.ref_keywords")
def _build_special_ref_keywords(
    cond: SpecialRefKeywordsCondition, params: Params, ref: Ref,
) -> tuple[str, set[str]]:
    """引用关键字匹配：EXISTS(ref_value > 0)——同 has_ref_tag
    （ref_value = is_reference ? origin : NULL，纯引用行 value=0 必须读此列）。"""
    return _keyword_exists(cond, "ref_value", params, ref)


# ── classes ─────────────────────────────────────────────────────────────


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


# ── race ────────────────────────────────────────────────────────────────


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


# ── set ─────────────────────────────────────────────────────────────────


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
                _string_match(atom["format"], atom["value"], f"(ct.plain_text ->> '{loc}')", params)
                for loc in locales
            ]
            locale_sql = _join_or(parts)
            if atom["negated"]:
                locale_sql = f"NOT ({locale_sql})"
            group_sqls.append(locale_sql)
        atom_sqls.append(_join_and(group_sqls))
    return _join_or(atom_sqls), {"card_text"}
