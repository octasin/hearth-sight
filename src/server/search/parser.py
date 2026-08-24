"""Search query parser — raw strings → structured Conditions.

Pure functions: input `list[list[str]]` (OR groups of AND units),
output `(Groups, diagnostics)`. Never crashes on invalid input —
rejected units produce warnings and are excluded from output.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal, TypeAlias

from src.server.infra.tag_enum import tag_enum as _te
from src.server.infra.tag_registry import tag_registry as _tr
from src.server.search.condition import (
    CardAssetNumberCondition,
    CardAssetStringCondition,
    CompositeLabelCondition,
    Condition,
    FulltextCondition,
    Groups,
    LabelAtom,
    NumberAtom,
    SpecialClassesCondition,
    SpecialKeywordsCondition,
    SpecialRaceCondition,
    SpecialRefKeywordsCondition,
    SpecialSetCondition,
    SpecialStandardCondition,
    SpecialWildCondition,
    SpecialBaconRacePoolCondition,
    SpecialBannedBaconRacePoolCondition,
    StringAtom,
    TagBitfieldCondition,
    TagBooleanCondition,
    TagEnumCondition,
    TagNumberCondition,
)
from src.server.search.field_resolver import _FieldResolved, _resolve_field
from src.server.search.tokenizer import (
    _KNOWN_LOCALES,
    _QUOTE_PAIRS,
    _find_arrow,
    _find_colon,
    _resolve_tag_for_hop,
    _split_inner,
    _strip_quotes,
)
from src.server.search.value_parser import (
    _parse_boolean_value,
    _parse_label_value,
    _parse_string_value,
    parse_number_value,
)

NumberAtomOp: TypeAlias = Literal["in", "gt", "gte", "lt", "lte", "between"]


@dataclass
class _ScopeMarker:
    inner: list[list[Condition]]


# 内部使用的 unit 类型：Condition 或 scope 展开标记
_Unit: TypeAlias = Condition | _ScopeMarker


# ── 顶层入口 ──────────────────────────────────────────────────────────


def parse(or_groups: list[list[str]]) -> tuple[Groups, dict]:
    """解析原始搜索字符串分组 → (Groups, diagnostics)。

    or_groups: 外层 OR，内层 AND。每个元素是原始字符串如 "费用:>5"。
    返回的 Groups 中，解析失败的 unit 被跳过，对应 warning 写入 diagnostics。
    """
    raw_groups: list[list[_Unit]] = []
    warnings: list[dict] = []
    applied = 0
    rejected = 0

    for gi, group in enumerate(or_groups):
        group_conds: list[_Unit] = []
        for ui, raw in enumerate(group):
            errored = False
            try:
                cond = _parse_unit(raw)
            except ValueError as exc:
                # 显式拒绝（hop 链违规等）带原因上抛，前端可展示
                errored = True
                cond = None
                warnings.append({
                    "group_idx": gi, "unit_idx": ui,
                    "reason": str(exc) or "解析失败",
                })
            except Exception:
                import logging
                logging.getLogger("hearthstone.search").exception(
                    "解析异常 group=%d unit=%d", gi, ui
                )
                errored = True
                cond = None
                warnings.append({
                    "group_idx": gi, "unit_idx": ui,
                    "reason": "解析失败",
                })
            if cond is not None:
                group_conds.append(cond)
                applied += 1
            else:
                if not errored:
                    warnings.append({
                        "group_idx": gi, "unit_idx": ui,
                        "reason": f"无法解析: {raw}",
                    })
                rejected += 1
        if group_conds:
            raw_groups.append(group_conds)

    # 展开 scope 标记
    conditions = _expand_scopes(raw_groups)

    # label 语义验证
    validated, label_warnings = _validate_labels(conditions)
    rejected += len(label_warnings)
    warnings.extend(label_warnings)

    return validated, {
        "applied": applied,
        "rejected": rejected,
        "warnings": warnings,
    }


# ── Unit 解析 ─────────────────────────────────────────────────────────


def _parse_unit(raw: str) -> _Unit | None:
    """单条原始字符串 → Condition。无法解析返回 None。"""
    # 0. hop 跳转链: [^]边->…->字段:值 —— 链与终端属性共同构成左值（本意模型）
    arrow_pos = _find_arrow(raw)
    if arrow_pos is not None:
        return _parse_hop_unit(raw)

    # 1. 普通 field:value / fulltext
    colon_at = _find_colon(raw)
    if colon_at < 0:
        return _build_fulltext(raw)

    field_name = raw[:colon_at].strip()
    rest = raw[colon_at + 1:]

    if not field_name:
        return None

    # 提取 locale 后缀: 名称.enUS → field=名称, locale=enUS
    locale: str | None = None
    dot_idx = field_name.rfind(".")
    if dot_idx > 0:
        suffix = field_name[dot_idx + 1:].lower()
        if suffix in _KNOWN_LOCALES:
            locale = suffix
            field_name = field_name[:dot_idx]

    # scope: 字段:「...」
    scope_idx = rest.find('\u300c')
    if scope_idx >= 0:
        return _build_scope(field_name, rest, scope_idx, locale)

    return _build_field(field_name, rest, locale)


# ── Hop 跳转链 ─────────────────────────────────────────────────────────


def _parse_hop_unit(raw: str) -> _Unit | None:
    """解析跳转链单元 `[^]边->…->字段:值`（2026-08-25 收口，本意模型）。

    链上每段边是 card_id 型 tag，`^`/`＾` 前缀 = 反跳；终端必须是
    `字段:值` 形态——fulltext / 嵌套单元显式拒绝。链上违规 raise ValueError，
    结构性不合法返回 None。
    """
    resolve_steps: list[dict] = []
    text = raw
    while True:
        pos = _find_arrow(text)
        if pos is None:
            break
        tag_name = text[:pos].strip()
        text = text[pos + 2:].strip()
        step = _parse_hop_step(tag_name)
        if step is None or not text:
            return None
        resolve_steps.append(step)

    if _find_colon(text) < 0:
        raise ValueError(f"跳转右侧必须是 字段:值 形态: {text}")
    terminal = _parse_unit(text)
    if terminal is None:
        return None
    if isinstance(terminal, _ScopeMarker):
        # 「」值域终端：resolve 挂到展开前的每个内层条件上
        for group in terminal.inner:
            for cond in group:
                cond["resolve"] = resolve_steps
        return terminal
    terminal["resolve"] = resolve_steps
    return terminal


def _parse_hop_step(tag_name: str) -> dict | None:
    """单个跳转边 `[^]tag名` → {tag_id, direction}。

    结构性不合法（空名）返回 None；未知 tag / 非 card_id 型 raise ValueError。
    """
    direction = "forward"
    if tag_name.startswith(("^", "\uff3e")):
        direction = "backward"
        tag_name = tag_name[1:].strip()
    if not tag_name:
        return None
    tag_id = _resolve_tag_for_hop(tag_name)
    if tag_id is None:
        raise ValueError(f"跳转标签未找到: {tag_name}")
    tag_type = _tr.data["tags"].get(str(tag_id), {}).get("type")
    if tag_type != "card_id":
        raise ValueError(f"跳转标签必须是 card_id 型: {tag_name}")
    return {"tag_id": tag_id, "direction": direction}


# ── Scope ─────────────────────────────────────────────────────────────


def _build_scope(field_name: str, rest: str, scope_idx: int,
                 locale: str | None) -> _ScopeMarker | None:
    """解析「」scope → 内部单元带上字段名递归解析。

    返回特殊标记，由 parse() 展开。
    """
    prefix = rest[:scope_idx]
    close_idx = rest.find('\u300d', scope_idx + 1)
    if close_idx < 0:
        return None
    inner = rest[scope_idx + 1:close_idx]
    if '\u300c' in inner:
        return None  # 禁止嵌套

    inner_groups = _split_inner(inner)
    if not inner_groups:
        return None

    # 给每个 unit 加上字段名前缀，然后解析
    negated = prefix.strip() in ('!', '\uff01')
    locale_suffix = f".{locale}" if locale else ""
    inner_conditions: list[list[Condition]] = []
    for group in inner_groups:
        conds: list[Condition] = []
        for unit in group:
            combined = f"{field_name}{locale_suffix}:{unit}"
            parsed = _parse_unit(combined)
            if parsed is not None and not isinstance(parsed, _ScopeMarker):
                cond = parsed
                if negated:
                    cond = _negate_condition(cond)
                conds.append(cond)
        if conds:
            inner_conditions.append(conds)

    if not inner_conditions:
        return None

    # 返回展开标记
    return _ScopeMarker(inner=inner_conditions)


# ── 字段解析 ──────────────────────────────────────────────────────────


def _build_field(field_name: str, value: str,
                 locale: str | None) -> Condition | None:
    """field:value → Condition。"""
    resolved = _resolve_field(field_name)
    if resolved is None:
        return None
    return _build_condition(resolved, value, locale)


def _build_fulltext(value: str) -> FulltextCondition:
    return {"type": "fulltext", "value": _strip_quotes(value)}


# ── 条件构建 ──────────────────────────────────────────────────────────


def _build_condition(
    resolved: _FieldResolved, raw_value: str, locale: str | None,
) -> Condition | None:
    """_FieldResolved + raw value → Condition dict。"""
    ct = resolved.cond_type

    # number 类型
    if ct in ("tag.number", "tag_raw.number", "card_asset.number"):
        atoms = parse_number_value(raw_value)
        if atoms is None:
            return None
        values = (tuple(atoms),)
        if ct == "card_asset.number":
            assert resolved.db_column is not None
            return CardAssetNumberCondition(  # type: ignore[typeddict-item]
                type=ct, db_column=resolved.db_column, values=values)
        assert resolved.tag_id is not None
        return TagNumberCondition(  # type: ignore[typeddict-item]
            type=ct, tag_id=resolved.tag_id, values=values)

    # boolean 类型
    if ct in ("tag.boolean", "special.standard", "special.wild"):
        bool_val = _parse_boolean_value(raw_value)
        if bool_val is None:
            return None
        if ct == "tag.boolean":
            assert resolved.tag_id is not None
            return TagBooleanCondition(  # type: ignore[typeddict-item]
                type=ct, tag_id=resolved.tag_id, value=bool_val)
        if ct == "special.standard":
            return SpecialStandardCondition(  # type: ignore[typeddict-item]
                type=ct, value=bool_val)
        return SpecialWildCondition(  # type: ignore[typeddict-item]
            type=ct, value=bool_val)

    # label 类型 (enum / bitfield / special.classes / special.race / etc.)
    if ct in ("tag.enum", "tag.bitfield", "special.classes", "special.race",
              "special.keywords", "special.ref_keywords", "special.set",
              "special.bacon_race_pool", "special.banned_bacon_race_pool",
              "composite.label"):
        atoms = _parse_label_value(raw_value)
        if atoms is None:
            return None
        values = (tuple(atoms),)

        if ct == "tag.enum":
            assert resolved.tag_id is not None
            return TagEnumCondition(  # type: ignore[typeddict-item]
                type=ct, tag_id=resolved.tag_id, values=values)
        if ct == "tag.bitfield":
            assert resolved.tag_id is not None
            return TagBitfieldCondition(  # type: ignore[typeddict-item]
                type=ct, tag_id=resolved.tag_id, values=values)
        if ct == "composite.label":
            assert resolved.composite_label is not None
            assert resolved.sources is not None
            return CompositeLabelCondition(  # type: ignore[typeddict-item]
                type=ct, composite=resolved.composite_label,
                values=values, sources=resolved.sources)
        # special label
        return _build_special_label(ct, values, resolved.field_key)

    # string 类型
    if ct in ("card_asset.string", "card_asset.locale_string",
              "special.plain_text"):
        atoms = _parse_string_value(raw_value)
        if atoms is None:
            return None
        values = (tuple(atoms),)

        if ct == "card_asset.string":
            assert resolved.db_column is not None
            return CardAssetStringCondition(  # type: ignore[typeddict-item]
                type=ct, db_column=resolved.db_column, values=values)
        if ct == "card_asset.locale_string":
            assert resolved.db_column is not None
            result: dict[str, Any] = {
                "type": ct, "db_column": resolved.db_column, "values": values,
            }
            if locale is not None:
                result["locale"] = locale
            return result  # type: ignore[return-value]
        result = {"type": ct, "values": values}
        if locale is not None:
            result["locale"] = locale
        return result  # type: ignore[return-value]

    return None


def _build_special_label(
    ct: str, values: tuple[tuple[LabelAtom, ...], ...], _field_key: str | None,
) -> Condition:
    """special label 类型条件构建。"""
    if ct == "special.classes":
        return SpecialClassesCondition(type=ct, values=values)  # type: ignore[typeddict-item]
    if ct == "special.race":
        return SpecialRaceCondition(type=ct, values=values)  # type: ignore[typeddict-item]
    if ct == "special.keywords":
        return SpecialKeywordsCondition(type=ct, values=values)  # type: ignore[typeddict-item]
    if ct == "special.ref_keywords":
        return SpecialRefKeywordsCondition(type=ct, values=values)  # type: ignore[typeddict-item]
    if ct == "special.set":
        return SpecialSetCondition(type=ct, values=values)  # type: ignore[typeddict-item]
    if ct == "special.bacon_race_pool":
        return SpecialBaconRacePoolCondition(type=ct, values=values)  # type: ignore[typeddict-item]
    if ct == "special.banned_bacon_race_pool":
        return SpecialBannedBaconRacePoolCondition(type=ct, values=values)  # type: ignore[typeddict-item]
    # fallback
    return SpecialKeywordsCondition(type=ct, values=values)  # type: ignore[typeddict-item]


# ── Scope 展开 ────────────────────────────────────────────────────────


def _expand_scopes(groups: list[list[_Unit]]) -> list[list[Condition]]:
    """展开 scope 标记。

    scope 内 OR → 复制外层 group；scope 内 AND → 合并到当前 group。
    多个 scope 先分解第一个，再递归处理展开结果。
    """
    for gi, group in enumerate(groups):
        for ci, unit in enumerate(group):
            if isinstance(unit, _ScopeMarker):
                inner: list[list[Condition]] = unit.inner
                prefix = group[:ci]
                suffix = group[ci + 1:]
                result: list[list[_Unit]] = []
                for inner_group in inner:
                    result.append(prefix + inner_group + suffix)
                # 替换当前 group，递归展开剩余 scope
                new_groups: list[list[_Unit]] = (
                    groups[:gi] + result + groups[gi + 1:]
                )
                return _expand_scopes(new_groups)
    # 所有 scope 已展开，cast 为 Condition only
    return groups  # type: ignore[return-value]


def _negate_condition(cond: Condition) -> Condition:
    """翻转条件中所有 atom 的 negated 位。"""
    c = dict(cond)
    ctype = c.get("type", "")
    vals = c.get("values")
    if vals is None:
        return cond

    negate_fn = _NEGATE_DISPATCH.get(ctype)
    if negate_fn:
        c["values"] = negate_fn(vals)
    return c  # type: ignore[return-value]


def _negate_label_vals(vals: tuple) -> tuple[tuple[LabelAtom, ...], ...]:
    return tuple(
        tuple(LabelAtom(negated=not a["negated"], labels=list(a["labels"]))
              for a in atom_group)
        for atom_group in vals
    )


def _negate_number_vals(vals: tuple) -> tuple[tuple[NumberAtom, ...], ...]:
    return tuple(
        tuple(_negate_number_atom(a) for a in atom_group)
        for atom_group in vals
    )


def _negate_number_atom(a: NumberAtom) -> NumberAtom:
    """翻转单个 NumberAtom 的 negated 位。"""
    op: NumberAtomOp = a["op"]
    negated = not a["negated"]
    if op == "in":
        return NumberAtom(op=op, negated=negated, values=list(a.get("values", [])))
    elif op == "between":
        return NumberAtom(op=op, negated=negated, low=a.get("low", 0), high=a.get("high", 0))
    else:
        return NumberAtom(op=op, negated=negated, value=a.get("value", 0))


def _negate_string_vals(vals: tuple) -> tuple[tuple[StringAtom, ...], ...]:
    return tuple(
        tuple(StringAtom(
            negated=not a["negated"], format=a["format"], value=a["value"],
        ) for a in atom_group)
        for atom_group in vals
    )


_NEGATE_DISPATCH: dict[str, Any] = {
    "tag.number": _negate_number_vals,
    "tag_raw.number": _negate_number_vals,
    "card_asset.number": _negate_number_vals,
    "tag.enum": _negate_label_vals,
    "tag.bitfield": _negate_label_vals,
    "special.classes": _negate_label_vals,
    "special.race": _negate_label_vals,
    "special.keywords": _negate_label_vals,
    "special.ref_keywords": _negate_label_vals,
    "special.set": _negate_label_vals,
    "special.bacon_race_pool": _negate_label_vals,
    "special.banned_bacon_race_pool": _negate_label_vals,
    "composite.label": _negate_label_vals,
    "card_asset.string": _negate_string_vals,
    "card_asset.locale_string": _negate_string_vals,
    "special.plain_text": _negate_string_vals,
}


# ── Label 语义验证 ───────────────────────────────────────────────────────


def _validate_labels(conditions: Groups) -> tuple[Groups, list[dict]]:
    """验证 label 条件中的标签是否存在于对应枚举。

    无效标签从 atom 中剔除；若 atom 所有标签无效则移除 atom；
    若 condition 所有 atom 被移除则丢弃该 condition。
    """
    warnings: list[dict] = []
    validated: Groups = []

    for gi, group in enumerate(conditions):
        new_group: list[Condition] = []
        for ui, cond in enumerate(group):
            ct = cond.get("type", "")
            variant = _get_variant_for_cond(cond)
            if variant is None:
                new_group.append(cond)
                continue

            vals = cond.get("values")
            if vals is None:
                new_group.append(cond)
                continue

            new_vals: list[tuple[LabelAtom, ...]] = []
            for atom_group in vals:
                new_atoms: list[LabelAtom] = []
                for atom in atom_group:
                    labels = atom.get("labels", [])
                    valid: list[str] = []
                    invalid: list[str] = []
                    for label in labels:
                        if _te.get_value(variant, label):
                            valid.append(label)
                        elif ct == "special.bacon_race_pool" and label == "中立":
                            # 中立 = 无绑定 tag（NOT EXISTS 语义），不在种族枚举内，白名单放行
                            valid.append(label)
                        else:
                            invalid.append(label)

                    if invalid:
                        warnings.append({
                            "group_idx": gi, "unit_idx": ui,
                            "reason": f"未知标签: {', '.join(invalid)}（{variant}）",
                        })

                    if valid:
                        new_atoms.append(LabelAtom(
                            negated=atom["negated"],
                            labels=valid,
                        ))

                if new_atoms:
                    new_vals.append(tuple(new_atoms))

            if new_vals:
                new_cond = dict(cond)
                new_cond["values"] = tuple(new_vals)
                new_group.append(new_cond)  # type: ignore[arg-type]

        if new_group:
            validated.append(new_group)

    return validated, warnings


def _get_variant_for_cond(cond: Condition) -> str | None:
    """获取 label 条件对应的 tag_enum variant 名。"""
    ct = cond.get("type", "")

    if ct in ("tag.enum", "tag.bitfield"):
        tag_id = cond.get("tag_id")
        if tag_id is None:
            return None
        tag_meta = _tr.data["tags"].get(str(tag_id), {})
        return tag_meta.get("enum_ref")

    if ct == "special.classes":
        return "s_classNames"
    if ct == "special.race":
        return "s_raceNames"
    if ct in ("special.bacon_race_pool", "special.banned_bacon_race_pool"):
        return "s_raceNamesBattlegrounds"

    # special.keywords / special.ref_keywords / special.set
    # 的标签来自非 tag_enum 数据源，暂不验证
    return None


# ── Order by 解析 ────────────────────────────────────────────────────────


# 不支持排序的类型——多值字段或布尔字段排序无意义
_UNORDERABLE_TYPES: set[str] = {
    "special.classes",
    "special.keywords",
    "special.ref_keywords",
    "special.standard",
    "special.wild",
    "tag.bitfield",
}


@dataclass
class OrderField:
    """单个排序字段——parser 产出，sql_builder 消费。"""
    resolved: _FieldResolved
    desc: bool = False  # False=ASC, True=DESC


def parse_order_by(units: list[dict]) -> tuple[list[OrderField], list[dict]]:
    """解析排序条目 → ([OrderField], warnings)。

    支持两种格式：
      - { text = "费用", desc = false }        → 走名称解析（用户输入）
      - { field = { source = "tag", id = 48 }, desc = false }
                                               → 走稳定格式直接构造（配置文件默认排序）
    """
    from src.server.search.field_resolver import resolve_from_stable

    fields: list[OrderField] = []
    warnings: list[dict] = []

    for i, unit in enumerate(units):
        if not unit.get("enabled", True):
            continue

        field_spec = unit.get("field")
        if field_spec is not None:
            # 稳定格式 — 直接构造 _FieldResolved
            try:
                resolved = resolve_from_stable(field_spec)
            except Exception:
                import logging
                logging.getLogger("hearthstone.search").exception(
                    "parse_order_by 解析异常 (stable): %s", field_spec
                )
                warnings.append({"index": i, "field": field_spec, "reason": "排序字段解析失败"})
                continue

            if resolved is None:
                warnings.append({"index": i, "field": field_spec, "reason": f"无法解析字段: {field_spec}"})
                continue

            if resolved.cond_type in _UNORDERABLE_TYPES:
                warnings.append({
                    "index": i, "field": field_spec,
                    "reason": f"该字段类型不支持排序: {resolved.cond_type}",
                })
                continue

            fields.append(OrderField(
                resolved=resolved,
                desc=unit.get("desc", False),
            ))
            continue

        text = (unit.get("text") or "").strip()
        if not text:
            continue

        try:
            resolved = _resolve_field(text)
        except Exception:
            import logging
            logging.getLogger("hearthstone.search").exception(
                "parse_order_by 解析异常: %s", text
            )
            warnings.append({"index": i, "text": text, "reason": "排序字段解析失败"})
            continue

        if resolved is None:
            warnings.append({"index": i, "text": text, "reason": f"未知字段: {text}"})
            continue

        if resolved.cond_type in _UNORDERABLE_TYPES:
            warnings.append({
                "index": i, "text": text,
                "reason": f"该字段类型不支持排序: {resolved.cond_type}",
            })
            continue

        fields.append(OrderField(
            resolved=resolved,
            desc=unit.get("desc", False),
        ))

    return fields, warnings
