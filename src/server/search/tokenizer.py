"""Search query tokenizer — low-level text scanning utilities.

Pure functions for finding colons, arrows, stripping quotes, and
splitting scope interiors.  No infra singletons except tag_registry
(for hop tag resolution).
"""

from __future__ import annotations

from src.server.infra.tag_registry import tag_registry as _tr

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


# ── Scope 内部切分 ─────────────────────────────────────────────────────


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


# ── 已知 locale ───────────────────────────────────────────────────────

_KNOWN_LOCALES = {
    "zhcn", "enus", "dede", "eses", "frfr", "itit", "jajp",
    "koko", "plpl", "ptbr", "ruru", "thth", "zhcn", "zhtw",
}
