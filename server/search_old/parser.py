"""Query string parser — recursive descent with error recovery.

Converts query strings like "费用:>5&类型:法术 火球" into an AST.
Invalid units are dropped with warnings; the parser never crashes on user input.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import TYPE_CHECKING

from .registry import FieldDef, Registry

# ── AST nodes ─────────────────────────────────────────────────────────────────


@dataclass
class TextNode:
    """Full-text search fragment."""
    value: str


@dataclass
class FieldNode:
    """Structured field search: field_name:value."""
    field: str          # canonical field name
    value: str          # raw value string (before type-specific parsing)
    negated: bool = False
    tag_id: int | None = None
    fd: "FieldDef | None" = None


@dataclass
class ScopeNode:
    """Scoped search: field_name:「...」"""
    field: str
    or_groups: list[list[FieldNode | TextNode | ScopeNode]]
    negated: bool = False
    tag_id: int | None = None
    fd: "FieldDef | None" = None


@dataclass
class Warning:
    message: str
    position: int


@dataclass
class QueryAST:
    """Top-level AST: OR groups of AND-connected nodes."""
    or_groups: list[list[FieldNode | TextNode | ScopeNode]] = field(default_factory=list)
    warnings: list[Warning] = field(default_factory=list)


# ── Token types ───────────────────────────────────────────────────────────────


class TK(Enum):
    SPACE = auto()
    AMP = auto()
    COLON = auto()       # : or ：
    NOT = auto()         # ! or ！
    SCOPE_OPEN = auto()  # 「
    SCOPE_CLOSE = auto() # 」
    BACKSLASH = auto()
    TEXT = auto()
    EOF = auto()


@dataclass
class Token:
    kind: TK
    value: str
    pos: int


# Characters that terminate a value token (outside quotes)
_DELIMITERS = {' ', '&', '\u300c', '\u300d', '"', '\u201c', '\u201d', '\u201e', '\u00ab'}
_QUOTE_CHARS = {'\u0022', '\u201c', '\u201d', '\u201e', '\u00ab'}
_QUOTE_PAIRS = {
    '\u0022': '\u0022',
    '\u201c': '\u201d',
    '\u201d': '\u201c',
    '\u201e': '\u201d',
    '\u00ab': '\u00bb',
}

# ── Lookup helpers ────────────────────────────────────────────────────────────


def _find_field(name: str, registry: Registry) -> "FieldDef | None":
    """Look up a field name across all sources."""
    lower = name.lower()
    fd = registry.card_fields.get(lower)
    if fd:
        return fd
    fd = registry.special_fields.get(lower)
    if fd:
        return fd
    # Set fields by name match
    if lower in ("set_id",):
        return FieldDef(name="set_id", type="number", source="set")  # type: ignore[call-arg]
    if lower in ("系列", "set", "cardset"):
        return FieldDef(name="系列", type="enum", source="set")  # type: ignore[call-arg]
    if lower in ("is_standard",):
        return FieldDef(name="is_standard", type="boolean", source="set")  # type: ignore[call-arg]
    if lower in ("is_wild",):
        return FieldDef(name="is_wild", type="boolean", source="set")  # type: ignore[call-arg]
    return None


# ── Tokenizer ─────────────────────────────────────────────────────────────────


def tokenize(query: str) -> list[Token]:
    tokens: list[Token] = []
    i = 0
    n = len(query)

    while i < n:
        ch = query[i]

        if ch == ' ':
            j = i + 1
            while j < n and query[j] == ' ':
                j += 1
            tokens.append(Token(TK.SPACE, query[i:j], i))
            i = j
            continue

        if ch == '&':
            tokens.append(Token(TK.AMP, '&', i))
            i += 1
            continue

        if ch in ('\uff1a', ':'):
            tokens.append(Token(TK.COLON, ch, i))
            i += 1
            continue

        if ch in ('\uff01', '!'):
            tokens.append(Token(TK.NOT, ch, i))
            i += 1
            continue

        if ch == '\u300c':
            tokens.append(Token(TK.SCOPE_OPEN, ch, i))
            i += 1
            continue

        if ch == '\u300d':
            tokens.append(Token(TK.SCOPE_CLOSE, ch, i))
            i += 1
            continue

        if ch == '\\':
            if i + 1 < n:
                tokens.append(Token(TK.TEXT, query[i:i + 2], i))
                i += 2
            else:
                tokens.append(Token(TK.TEXT, '\\', i))
                i += 1
            continue

        if ch in _QUOTE_CHARS:
            close_ch = _QUOTE_PAIRS.get(ch, ch)
            j = i + 1
            while j < n:
                if query[j] == close_ch and query[j - 1] != '\\':
                    j += 1
                    break
                j += 1
            closed = (j <= n and j > i + 1 and query[j - 1] == close_ch)
            inner = query[i + 1:j - 1] if closed else query[i + 1:j]
            tokens.append(Token(TK.TEXT, inner, i))
            i = j
            continue

        # Plain text — read until delimiter
        j = i
        while (j < n and query[j] not in _DELIMITERS
               and query[j] not in ('\uff1a', ':', '\uff01', '!', '\u300c', '\u300d', '\\')
               and query[j] not in _QUOTE_CHARS):
            j += 1
        if j == i:
            j = i + 1
        tokens.append(Token(TK.TEXT, query[i:j], i))
        i = j

    tokens.append(Token(TK.EOF, '', n))
    return tokens


# ── Parser ────────────────────────────────────────────────────────────────────


class ParseContext:
    def __init__(self, tokens: list[Token], registry: Registry):
        self.tokens = tokens
        self.registry = registry
        self.pos = 0
        self.warnings: list[Warning] = []

    def peek(self) -> Token:
        return self.tokens[self.pos]

    def advance(self) -> Token:
        t = self.tokens[self.pos]
        self.pos += 1
        return t

    def warn(self, msg: str, pos: int) -> None:
        self.warnings.append(Warning(msg, pos))


def parse(query: str, registry: Registry) -> QueryAST:
    """Parse a query string into an AST."""
    tokens = tokenize(query)
    ctx = ParseContext(tokens, registry)
    or_groups = _parse_query(ctx)

    # Warn about trailing garbage that _parse_query never reached
    while ctx.peek().kind not in (TK.EOF, TK.SCOPE_CLOSE):
        t = ctx.advance()
        ctx.warn(f"无法解析的剩余文本 '{t.value}'，已忽略", t.pos)

    return QueryAST(or_groups=or_groups, warnings=ctx.warnings)


def _parse_query(ctx: ParseContext) -> list[list[FieldNode | TextNode | ScopeNode]]:
    """query = or_group *(SP or_group)"""
    groups: list[list[FieldNode | TextNode | ScopeNode]] = []
    _skip_spaces(ctx)

    group = _parse_or_group(ctx)
    if group:
        groups.append(group)

    while ctx.peek().kind == TK.SPACE:
        ctx.advance()
        _skip_spaces(ctx)
        if ctx.peek().kind == TK.EOF:
            break
        group = _parse_or_group(ctx)
        if group:
            groups.append(group)

    return groups


def _skip_spaces(ctx: ParseContext) -> None:
    while ctx.peek().kind == TK.SPACE:
        ctx.advance()


def _parse_or_group(ctx: ParseContext) -> list[FieldNode | TextNode | ScopeNode]:
    """or_group = and_unit *("&" and_unit)"""
    units: list[FieldNode | TextNode | ScopeNode] = []

    unit = _parse_and_unit(ctx)
    if unit is not None:
        units.append(unit)
    elif ctx.peek().kind == TK.AMP:
        amp = ctx.advance()
        ctx.warn("孤立的 &，已忽略", amp.pos)
        _skip_spaces(ctx)
        unit = _parse_and_unit(ctx)
        if unit is not None:
            units.append(unit)

    while ctx.peek().kind == TK.AMP:
        amp = ctx.advance()
        _skip_spaces(ctx)
        unit = _parse_and_unit(ctx)
        if unit is not None:
            units.append(unit)
        else:
            ctx.warn("& 后无有效条件，已忽略", amp.pos)

    return units


def _parse_and_unit(ctx: ParseContext) -> FieldNode | TextNode | ScopeNode | None:
    """and_unit = field_unit / text_unit"""
    saved_pos = ctx.pos

    result = _parse_field_unit(ctx)
    if result is not None:
        return result

    ctx.pos = saved_pos
    result = _parse_text_unit(ctx)
    if result is not None:
        return result

    ctx.pos = saved_pos
    if ctx.peek().kind not in (TK.EOF, TK.SPACE, TK.AMP):
        t = ctx.advance()
        ctx.warn(f"无法解析 '{t.value}'，已忽略", t.pos)
        return None

    return None


def _parse_field_unit(ctx: ParseContext) -> FieldNode | ScopeNode | None:
    """field_unit = field_name (":" / "：") ["!"] value
                  / field_name (":" / "：") "「" or_group "」"
    """
    saved = ctx.pos
    _skip_spaces(ctx)

    if ctx.peek().kind != TK.TEXT:
        ctx.pos = saved
        return None

    name_tok = ctx.advance()
    field_name = name_tok.value

    _skip_spaces(ctx)
    if ctx.peek().kind not in (TK.COLON,):
        ctx.pos = saved
        return None

    ctx.advance()  # consume COLON
    _skip_spaces(ctx)

    # Resolve field name — try tag_lookup first, then card/set/special
    tag_id = ctx.registry.tag_lookup.get(field_name.lower())
    fd = None
    if tag_id is not None:
        # Find FieldDef by name match first (name could be "职业" or "tag199"),
        # fall back to first tag source FieldDef with matching tag_id
        for f in ctx.registry.fields:
            if f.name.lower() == field_name.lower() and f.tag_id == tag_id:
                fd = f
                break
        if fd is None:
            for f in ctx.registry.fields:
                if f.tag_id == tag_id and f.source in ("tag", "tag_raw"):
                    fd = f
                    break
    else:
        fd = _find_field(field_name, ctx.registry)

    if fd is None and tag_id is None:
        ctx.pos = saved
        return None

    canonical = fd.name if fd else field_name
    resolved_tag_id = tag_id or (fd.tag_id if fd else None)

    # Check for NOT
    negated = False
    if ctx.peek().kind == TK.NOT:
        ctx.advance()
        _skip_spaces(ctx)
        if ctx.peek().kind in (TK.SPACE, TK.AMP, TK.SCOPE_CLOSE, TK.EOF):
            return FieldNode(field=canonical, value="", negated=False,
                             tag_id=resolved_tag_id, fd=fd)
        negated = True

    # Check for scope 「
    if ctx.peek().kind == TK.SCOPE_OPEN:
        ctx.advance()
        inner_groups = _parse_query(ctx)
        if ctx.peek().kind == TK.SCOPE_CLOSE:
            ctx.advance()
            return ScopeNode(field=canonical, or_groups=inner_groups, negated=negated,
                             tag_id=resolved_tag_id, fd=fd)
        else:
            ctx.warn("未闭合的「，已丢弃", ctx.peek().pos)
            return None

    value_node = _parse_value(ctx)
    if value_node is None:
        return FieldNode(field=canonical, value="", negated=negated,
                         tag_id=resolved_tag_id, fd=fd)

    return FieldNode(field=canonical, value=value_node, negated=negated,
                     tag_id=resolved_tag_id, fd=fd)


def _parse_text_unit(ctx: ParseContext) -> TextNode | None:
    """text_unit = value — consumes tokens until SPACE, AMP, SCOPE_CLOSE, or EOF."""
    _skip_spaces(ctx)

    parts: list[str] = []
    while ctx.peek().kind not in (TK.SPACE, TK.AMP, TK.SCOPE_CLOSE, TK.EOF, TK.SCOPE_OPEN):
        t = ctx.advance()
        parts.append(t.value)

    if not parts:
        return None

    return TextNode(value="".join(parts))


def _parse_value(ctx: ParseContext) -> str | None:
    """Parse a field value: reads TEXT tokens until delimiter."""
    _skip_spaces(ctx)

    parts: list[str] = []
    while ctx.peek().kind == TK.TEXT:
        t = ctx.advance()
        parts.append(t.value)

    if not parts:
        return None

    return "".join(parts)


# ── Number value parsing ──────────────────────────────────────────────────────


def parse_number_value(value: str) -> tuple[str, dict] | None:
    """Parse a number field value into (op, params).

    Returns None for invalid number expressions.
    Valid: n, >n, <n, >=n, <=n, n-m, n|m|..., null
    n? means "= n OR tag absent"
    """
    if value == "null":
        return ("is_null", {})
    if value == "null?":
        return ("is_null", {})

    op_match = re.match(r"^(>=|<=|>|<)", value)
    op_prefix = ""
    rest = value
    if op_match:
        op_prefix = op_match.group(1)
        rest = rest[len(op_prefix):]

    parts = rest.split("|")
    if not parts:
        return None

    conditions: list[tuple[str, int, int | None]] = []
    has_nullable = False

    for p in parts:
        atom_nullable = "?" in p
        if atom_nullable:
            p = p.replace("?", "")
            has_nullable = True

        range_match = re.match(r"^(\d+)-(\d+)$", p)
        if range_match:
            a, b = int(range_match.group(1)), int(range_match.group(2))
            conditions.append(("between", a, b))
            continue

        if not re.match(r"^\d+$", p):
            return None

        val = int(p)
        if op_prefix:
            op_map = {">": "gt", "<": "lt", ">=": "gte", "<=": "lte"}
            conditions.append((op_map[op_prefix], val, None))
        else:
            conditions.append(("eq", val, None))

    if not conditions:
        return None

    return ("compound", {
        "conditions": conditions,
        "nullable": has_nullable,
        "op_prefix": op_prefix,
    })
