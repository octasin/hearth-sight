"""Search value parser — right-hand-side value → typed atoms.

Pure functions: parse number/label/string/boolean values into their
respective Atom types.  Never crashes on invalid input — returns None.
"""

from __future__ import annotations

import re
from typing import Literal, TypeAlias

from src.server.search.condition import (
    LabelAtom,
    NumberAtom,
    StringAtom,
)

NumberAtomOp: TypeAlias = Literal["in", "gt", "gte", "lt", "lte", "between"]

# ── 正则安全限制 ─────────────────────────────────────────────────────────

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


# ── 数值解析 ─────────────────────────────────────────────────────────────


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


# ── 标签解析 ─────────────────────────────────────────────────────────────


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

    from src.server.search.tokenizer import _strip_quotes
    s = _strip_quotes(s)

    if not s:
        return None

    labels = [lbl.strip() for lbl in s.split("|") if lbl.strip()]
    if not labels:
        return None

    return [LabelAtom(negated=negated, labels=labels)]


# ── 字符串解析 ───────────────────────────────────────────────────────────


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

    from src.server.search.tokenizer import _strip_quotes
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


# ── 布尔解析 ─────────────────────────────────────────────────────────────


def _parse_boolean_value(raw: str) -> bool | None:
    """解析布尔右值 → bool。"""
    v = raw.strip().lower()
    if v in ("true", "1"):
        return True
    if v in ("false", "0"):
        return False
    return None
