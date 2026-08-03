"""Tag condition SQL handlers — tag number / enum / bitfield / boolean."""

from __future__ import annotations

from src.server.search.condition import (
    TagBitfieldCondition,
    TagBooleanCondition,
    TagEnumCondition,
    TagNumberCondition,
)
from src.server.search.sql_builder import (
    Params,
    Ref,
    _bit_labels,
    _enum_labels,
    _join_and,
    _join_or,
    _number_atom_sql,
    register,
)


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
