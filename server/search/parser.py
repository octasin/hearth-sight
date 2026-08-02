"""Search query parser — raw strings → structured Conditions.

Pure functions: input `list[list[str]]` (OR groups of AND units),
output `(Groups, diagnostics)`. Never crashes on invalid input —
rejected units produce warnings and are excluded from output.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Literal, TypeAlias

from src.server.infra.card_asset_registry import card_asset_registry as _car

# 正则安全限制——防灾难性回溯拖垮 PG
_MAX_REGEX_LENGTH = 200
# 嵌套量词模式：捕获组内含量词，自身又跟量词 → 指数级回溯
_DANGEROUS_REGEX = re.compile(r'\([^)]*[+*?]\{[^}]*\}[^)]*\)[+*?]|\([^)]*[+*?][^)]*\)[+*?]')


def _validate_regex(pattern: str) -> bool:
    """检查正则是否安全可接受。拒绝过长或含嵌套量词的模式。"""
    if len(pattern) > _MAX_REGEX_LENGTH:
        return False
    if _DANGEROUS_REGEX.search(pattern):
        return False
    try:
        re.compile(pattern)
    except re.error:
        return False
    return True
from src.server.infra.composite_registry import composite_registry as _cr
from src.server.infra.special_field_registry import special_field_registry as _sfr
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
    StringAtom,
    TagBitfieldCondition,
    TagBooleanCondition,
    TagEnumCondition,
    TagNumberCondition,
)

NumberAtomOp: TypeAlias = Literal["in", "gt", "gte", "lt", "lte", "between"]


@dataclass
class _ScopeMarker:
    inner: list[list[Condition]]


# 内部使用的 unit 类型：Condition 或 scope 展开标记
_Unit: TypeAlias = Condition | _ScopeMarker

# ── 引号对 ────────────────────────────────────────────────────────────

_QUOTE_PAIRS = {
    '"': '"', '\u201c': '\u201d', '\u201d': '\u201c',
    '\u201e': '\u201d', '\u00ab': '\u00bb',
}


def _strip_quotes(s: str) -> str:
    """去掉首尾匹配的引号。"""
    if len(s) < 2:
        return s
    for open_q, close_q in _QUOTE_PAIRS.items():
        if s.startswith(open_q) and s.endswith(close_q):
            return s[len(open_q):-len(close_q)]
    return s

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
    # 0. hop 跳转: tag->条件（正跳）或 tag<-条件（反跳）
    #    箭头两边都是 左=tag名 右=条件，方向决定 resolve direction
    arrow = _find_arrow(raw)
    if arrow is not None:
        pos, direction = arrow
        tag_name = raw[:pos].strip()
        rest = raw[pos + 2:].strip()

        if not tag_name or not rest:
            return None
        tag_id = _resolve_tag_for_hop(tag_name)
        if tag_id is None:
            raise ValueError(f"跳转标签未找到: {tag_name}")
        inner = _parse_unit(rest)
        if inner is None or isinstance(inner, _ScopeMarker):
            return None
        existing = inner.get("resolve", [])
        inner["resolve"] = [{"tag_id": tag_id, "direction": direction}] + existing
        return inner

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


# ── Hop 语法: <- / -> ──────────────────────────────────────────────────


def _find_arrow(text: str) -> tuple[int, str] | None:
    """找到顶层 `->` 或 `<-` 的位置与方向。跳过引号和「」内部。"""
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '-' and i + 1 < n and text[i + 1] == '>':
            return (i, "forward")
        if ch == '<' and i + 1 < n and text[i + 1] == '-':
            return (i, "backward")
        if ch in _QUOTE_PAIRS:
            close = _QUOTE_PAIRS[ch]
            i += 1
            while i < n and text[i] != close:
                i += 1
            i += 1
            continue
        if ch == '\u300c':
            i += 1
            while i < n and text[i] != '\u300d':
                i += 1
            if i < n:
                i += 1
            continue
        i += 1
    return None


def _resolve_tag_for_hop(name: str) -> int | None:
    """按名字查找 tag_id（用于 hop 跳转）。查 tag_registry 的 name / aliases。

    返回 tag_id 或 None（未找到）。
    """
    return _tr.find_tag(name)


# ── 冒号查找 ──────────────────────────────────────────────────────────


def _find_colon(text: str) -> int:
    """找到顶层冒号位置（跳过引号和「」内部）。未找到返回 -1。"""
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch in (':', '\uff1a'):
            return i
        if ch in _QUOTE_PAIRS:
            close = _QUOTE_PAIRS[ch]
            i += 1
            while i < n and text[i] != close:
                i += 1
            i += 1
            continue
        if ch == '\u300c':
            i += 1
            while i < n and text[i] != '\u300d':
                i += 1
            if i < n:
                i += 1
            continue
        i += 1
    return -1


# ── Scope ─────────────────────────────────────────────────────────────


def _split_inner(text: str) -> list[list[str]]:
    """在 scope 内部按空格和 & 切分为 OR/AND 分组。"""
    groups: list[list[str]] = []
    current: list[str] = []
    buf: list[str] = []
    i, n = 0, len(text)

    while i < n:
        ch = text[i]

        if ch in _QUOTE_PAIRS:
            close = _QUOTE_PAIRS[ch]
            buf.append(ch); i += 1
            while i < n:
                buf.append(text[i])
                if text[i] == close:
                    i += 1; break
                i += 1
            continue

        if ch == '&':
            t = ''.join(buf).strip()
            if t: current.append(t)
            buf = []; i += 1
            continue

        if ch == ' ':
            t = ''.join(buf).strip()
            if t: current.append(t)
            if current:
                groups.append(current)
                current = []
            buf = []; i += 1
            while i < n and text[i] == ' ':
                i += 1
            continue

        buf.append(ch); i += 1

    t = ''.join(buf).strip()
    if t: current.append(t)
    if current: groups.append(current)
    return groups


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


# ── 字段名 → 类型解析 ─────────────────────────────────────────────────


class _FieldResolved:
    """字段名 → 搜索 type + 上下文信息的解析结果。"""

    def __init__(
        self,
        cond_type: str,
        *,
        tag_id: int | None = None,
        db_column: str | None = None,
        composite_label: str | None = None,
        sources: list[dict[str, Any]] | None = None,
        field_key: str | None = None,
    ):
        self.cond_type = cond_type
        self.tag_id = tag_id
        self.db_column = db_column
        self.composite_label = composite_label
        self.sources = sources
        self.field_key = field_key


def _resolve_field(name: str) -> _FieldResolved | None:
    """按优先级解析字段名 → _FieldResolved。

    顺序: tag_raw(tag{id}) → tag → card_asset → composite → special
    """
    lower = name.lower()

    # 0. tag{id} → tag_raw.number
    m = re.match(r'^tag(\d+)$', lower)
    if m:
        return _FieldResolved("tag_raw.number", tag_id=int(m.group(1)))

    # 1. tag_registry
    tag_id = _tr.find_tag(name)
    if tag_id is not None:
        tag_meta = _tr.data["tags"].get(str(tag_id), {})
        tag_type = tag_meta.get("type", "unknown")

        # type → search condition type
        if tag_type == "bool":
            return _FieldResolved("tag.boolean", tag_id=tag_id)
        elif tag_type == "enum":
            return _FieldResolved("tag.enum", tag_id=tag_id)
        elif tag_type == "bitfield":
            return _FieldResolved("tag.bitfield", tag_id=tag_id)
        else:
            # scalar, card_id, deck_id, subset_id, tag_id, unknown
            return _FieldResolved("tag.number", tag_id=tag_id)

    # 2. card_asset_registry
    # 先尝试裸列名（大小写不敏感匹配 PG 列名）
    bare_col = _find_bare_column(name)
    if bare_col is not None:
        field_meta = _car.data["fields"][bare_col]
        asset_type = field_meta.get("type", "string")
        return _FieldResolved(
            _asset_cond_type(asset_type),
            db_column=bare_col,
        )

    field_name = _car.find_field(name)
    if field_name is not None:
        field_meta = _car.data["fields"].get(field_name, {})
        asset_type = field_meta.get("type", "string")
        return _FieldResolved(
            _asset_cond_type(asset_type),
            db_column=field_name,
        )

    # 3. composite_registry
    for f in _cr.data.get("fields", []):
        if f.get("label", "").lower() == lower:
            return _FieldResolved(
                "composite.label",
                composite_label=f["label"],
                sources=f.get("sources", []),
            )

    # 4. special_field_registry
    for field_key, finfo in _sfr.data.get("fields", {}).items():
        if finfo.get("label", "").lower() == lower:
            return _resolve_special(field_key, finfo)
        for alias in finfo.get("aliases", []):
            if alias.lower() == lower:
                return _resolve_special(field_key, finfo)

    return None


def _find_bare_column(name: str) -> str | None:
    """大小写不敏感匹配 card_asset_data 裸列名。未找到返回 None。"""
    lower = name.lower()
    for col in _car.data.get("fields", {}):
        if col.lower() == lower:
            return col
    return None


def _asset_cond_type(asset_type: str) -> str:
    """card_asset type → Condition type。"""
    if asset_type == "locale_string":
        return "card_asset.locale_string"
    elif asset_type == "number":
        return "card_asset.number"
    else:
        return "card_asset.string"


def _resolve_special(field_key: str, _finfo: dict) -> _FieldResolved:
    """special field → Condition type 映射。"""
    if field_key in ("classes", "race", "keywords", "ref_keywords", "set"):
        return _FieldResolved(f"special.{field_key}", field_key=field_key)
    elif field_key in ("standard", "wild"):
        return _FieldResolved(f"special.{field_key}", field_key=field_key)
    elif field_key == "plain_text":
        return _FieldResolved("special.plain_text", field_key=field_key)
    # fallback
    return _FieldResolved(f"special.{field_key}", field_key=field_key)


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
    # fallback
    return SpecialKeywordsCondition(type=ct, values=values)  # type: ignore[typeddict-item]


# ── 右值解析──────────────────────────────────────────────────────────


def parse_number_value(raw: str) -> list[NumberAtom] | None:
    """解析数值右值 → NumberAtom 列表。

    支持: n, !n, n|m|..., >n, >=n, <n, <=n, n~m, null,
          以及 ! 前缀变体。
    """
    if not raw:
        return None

    # 顶层 ! 取反
    negated = False
    s = raw
    if s.startswith('!') or s.startswith('\uff01'):
        negated = True
        s = s[1:]

    if not s:
        return None

    # null
    if s.lower() == "null":
        return [NumberAtom(op="in", negated=negated, values=[None])]

    # 比较运算符 > >= < <=
    m = re.match(r'^(>=|<=|>|<)(.+)$', s)
    if m:
        _OP_MAP: dict[str, NumberAtomOp] = {">": "gt", ">=": "gte", "<": "lt", "<=": "lte"}
        op = _OP_MAP[m.group(1)]
        rest = m.group(2)
        if not rest or not re.match(r'^\d+$', rest):
            return None
        return [NumberAtom(op=op, negated=negated, value=int(rest))]

    # | 分割多值
    parts = s.split("|")
    atoms: list[NumberAtom] = []
    for p in parts:
        p = p.strip()
        if not p:
            continue

        # null in multi-value
        if p.lower() == "null":
            atoms.append(NumberAtom(op="in", negated=negated, values=[None]))
            continue

        # ~ 范围
        range_m = re.match(r'^(\d+)~(\d+)$', p)
        if range_m:
            atoms.append(NumberAtom(
                op="between", negated=negated,
                low=int(range_m.group(1)), high=int(range_m.group(2)),
            ))
            continue

        # 比较运算符 > >= < <=
        comp_m = re.match(r'^(>=|<=|>|<)(\d+)$', p)
        if comp_m:
            _op_map: dict[str, NumberAtomOp] = {">": "gt", ">=": "gte", "<": "lt", "<=": "lte"}
            atoms.append(NumberAtom(
                op=_op_map[comp_m.group(1)], negated=negated,
                value=int(comp_m.group(2)),
            ))
            continue

        # 纯数字
        if re.match(r'^\d+$', p):
            atoms.append(NumberAtom(op="in", negated=negated, values=[int(p)]))
            continue

        return None

    if not atoms:
        return None

    # 合并 in atoms 的 values
    return _merge_in_atoms(atoms, negated)


def _merge_in_atoms(atoms: list[NumberAtom], default_negated: bool) -> list[NumberAtom]:
    """合并同一 negated 状态的 in atoms 到单个 atom。"""
    merged: list[NumberAtom] = []
    in_vals: list[int | None] = []
    in_neg: bool | None = None

    def flush_in() -> None:
        if in_vals or in_neg is not None:
            merged.append(NumberAtom(
                op="in",
                negated=in_neg if in_neg is not None else default_negated,
                values=list(in_vals),
            ))

    for a in atoms:
        if a["op"] == "in":
            if in_neg is None:
                in_neg = a["negated"]
            if a["negated"] == in_neg:
                in_vals.extend(a["values"])
            else:
                flush_in()
                in_vals = list(a["values"])
                in_neg = a["negated"]
        else:
            flush_in()
            in_vals = []
            in_neg = None
            merged.append(a)

    flush_in()
    return merged


def _parse_label_value(raw: str) -> list[LabelAtom] | None:
    """解析标签右值 → LabelAtom 列表。

    支持: 标签名, !标签名, 标签|标签, !标签|标签
    """
    if not raw:
        return None

    negated = False
    s = raw
    if s.startswith('!') or s.startswith('\uff01'):
        negated = True
        s = s[1:]

    s = _strip_quotes(s)

    if not s:
        return None

    labels = [lbl.strip() for lbl in s.split("|") if lbl.strip()]
    if not labels:
        return None

    return [LabelAtom(negated=negated, labels=labels)]


def _parse_string_value(raw: str) -> list[StringAtom] | None:
    """解析字符串右值 → StringAtom 列表。

    支持: value (substring), !value, =value (exact), !=value,
          /regex/ (regex), !/regex/
    """
    if not raw:
        return None

    negated = False
    s = raw
    if s.startswith('!') or s.startswith('\uff01'):
        negated = True
        s = s[1:]

    if not s:
        return None

    s = _strip_quotes(s)

    # regex: /pattern/
    if s.startswith('/'):
        if s.endswith('/') and len(s) > 2:
            pattern = s[1:-1]
            if not _validate_regex(pattern):
                return None
            return [StringAtom(format="regex", negated=negated, value=pattern)]
        return None  # malformed regex attempt

    # exact: =value
    if s.startswith('='):
        return [StringAtom(format="exact", negated=negated, value=s[1:])]

    # substring (default)
    return [StringAtom(format="substring", negated=negated, value=s)]


def _parse_boolean_value(raw: str) -> bool | None:
    """解析布尔右值 → bool。"""
    v = raw.strip().lower()
    if v in ("true", "1"):
        return True
    if v in ("false", "0"):
        return False
    return None


# ── 已知 locale ───────────────────────────────────────────────────────

_KNOWN_LOCALES = {
    "zhcn", "enus", "dede", "eses", "frfr", "itit", "jajp",
    "koko", "plpl", "ptbr", "ruru", "thth", "zhcn", "zhtw",
}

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

    每条 {"text": "费用", "desc": false, "enabled": true}。
    只保留 enabled=true 且左值合法的条目，非法的生成 warning。
    """
    fields: list[OrderField] = []
    warnings: list[dict] = []

    for i, unit in enumerate(units):
        if not unit.get("enabled", True):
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
