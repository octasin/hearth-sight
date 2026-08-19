"""卡牌描述的文本 diff——将普通和金卡描述合并为单段 HTML，差异处以双色 chip 标记。"""

from difflib import SequenceMatcher

# 两个差异段之间的共同文本如果 ≤ 此长度，合并为一段更大的差异
_MIN_EQUAL_MERGE = 2


def diff_texts(normal: str | None, golden: str | None) -> str:
    """返回合并后的 HTML 文本。

    规则：
    - golden 为空或与 normal 相同时 → 返回 normal 原文（无标记）
    - 有差异时，差异词段包装为 <span class="diff-chip">，内含普通版和金卡版两个子 span

    HTML 结构：
        <span class="diff-chip">
            <span class="diff-chip-item diff-normal">+2</span>
            <span class="diff-chip-item diff-golden">+4</span>
        </span>
    """
    if normal is None:
        normal = ""
    if golden is None:
        golden = ""

    if not golden or normal == golden:
        return normal

    sm = SequenceMatcher(None, normal, golden)
    opcodes = sm.get_opcodes()
    merged = _merge_short_gaps(opcodes)

    parts: list[str] = []
    for tag, i1, i2, j1, j2 in merged:
        n_text = normal[i1:i2]
        g_text = golden[j1:j2]
        if tag == "equal":
            parts.append(_esc(n_text))
        elif n_text and g_text:
            parts.append(
                '<span class="diff-chip">'
                f'<span class="diff-chip-item diff-normal">{_esc(n_text)}</span>'
                f'<span class="diff-chip-item diff-golden">{_esc(g_text)}</span>'
                "</span>"
            )
        elif n_text:
            parts.append(
                '<span class="diff-chip">'
                f'<span class="diff-chip-item diff-normal">{_esc(n_text)}</span>'
                "</span>"
            )
        elif g_text:
            parts.append(
                '<span class="diff-chip">'
                f'<span class="diff-chip-item diff-golden">{_esc(g_text)}</span>'
                "</span>"
            )

    return "".join(parts)


def _merge_short_gaps(opcodes):
    """合并被短 equal 段分隔的相邻差异段。

    例如 replace('一','2') + equal('张') + insert('',' ')
    → 合并为 replace('一张', '2张 ')
    """
    result: list[tuple] = []
    i = 0
    while i < len(opcodes):
        tag, i1, i2, j1, j2 = opcodes[i]
        if tag == "equal":
            result.append(opcodes[i])
            i += 1
            continue

        # 进入一个差异段，开始累积
        n_start, n_end = i1, i2
        g_start, g_end = j1, j2
        i += 1

        while i < len(opcodes):
            next_tag, ni1, ni2, nj1, nj2 = opcodes[i]
            if next_tag == "equal":
                eq_len = ni2 - ni1
                if eq_len <= _MIN_EQUAL_MERGE and i + 1 < len(opcodes) and opcodes[i + 1][0] != "equal":
                    # 短 equal 后紧跟差异 → 吞并 equal + 下一个差异
                    n_end = opcodes[i + 1][2]
                    g_end = opcodes[i + 1][4]
                    i += 2
                    continue
                else:
                    break
            elif next_tag in ("replace", "delete", "insert"):
                # 连续差异段直接合并
                n_end = ni2
                g_end = nj2
                i += 1
                continue
            else:
                break

        result.append(("replace", n_start, n_end, g_start, g_end))

    return result


def _esc(s: str) -> str:
    """HTML 转义文本内容。"""
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ═══════════════════════════════════════════════════════════════════════════════
# HTML-aware diff: 保留 <b>/<i> 标签，仅在文本内容上做 diff
# ═══════════════════════════════════════════════════════════════════════════════

import re

_TAG_RE = re.compile(r'(</?[bi]>)')


def _strip_tags(html: str) -> str:
    return _TAG_RE.sub("", html)


def _build_segments(html: str) -> list[dict]:
    parts = _TAG_RE.split(html)
    segments: list[dict] = []
    plain_pos = 0
    for p in parts:
        if not p:
            continue
        if _TAG_RE.fullmatch(p):
            segments.append({"type": "tag", "text": p})
        else:
            start = plain_pos
            plain_pos += len(p)
            segments.append({"type": "text", "text": p, "start": start, "end": plain_pos})
    return segments


def diff_html_text(normal_html: str | None, golden_html: str | None) -> str:
    """HTML-aware 版本的 diff_texts。保留 normal_html 中的 <b>/<i> 标签。"""
    if normal_html is None:
        normal_html = ""
    if golden_html is None:
        golden_html = ""

    normal_plain = _strip_tags(normal_html)
    golden_plain = _strip_tags(golden_html)

    if not golden_plain or normal_plain == golden_plain:
        return normal_html

    segments = _build_segments(normal_html)

    sm = SequenceMatcher(None, normal_plain, golden_plain)
    opcodes = _merge_short_gaps(sm.get_opcodes())

    result: list[str] = []
    op_idx = 0

    for seg in segments:
        if seg["type"] == "tag":
            result.append(seg["text"])
            continue

        pos = seg["start"]
        seg_end = seg["end"]

        while pos < seg_end:
            # Flush pure-insert opcodes sitting at current position
            while op_idx < len(opcodes):
                ot, on1, on2, og1, og2 = opcodes[op_idx]
                if not (on1 == on2 == pos):
                    break
                chip = _diff_chip("", golden_plain[og1:og2])
                result.append(chip)
                op_idx += 1

            if op_idx >= len(opcodes):
                result.append(_esc(seg["text"][pos - seg["start"]:]))
                pos = seg_end
                break

            op_tag, ni1, ni2, gj1, gj2 = opcodes[op_idx]

            if ni2 <= pos:
                op_idx += 1
                continue

            # Text-only gap between opcodes (shouldn't happen after merge)
            if ni1 > pos:
                gap_end = min(seg_end, ni1)
                result.append(_esc(normal_plain[pos:gap_end]))
                pos = gap_end
                continue

            overlap_end = min(seg_end, ni2)

            if op_tag == "equal":
                result.append(_esc(normal_plain[pos:overlap_end]))
            else:
                n_len = ni2 - ni1
                g_len = gj2 - gj1
                if n_len > 0:
                    g_pos = gj1 + int((pos - ni1) / n_len * g_len)
                    g_end_pos = gj1 + int((overlap_end - ni1) / n_len * g_len)
                else:
                    g_pos = gj1
                    g_end_pos = gj2

                n_chunk = normal_plain[pos:overlap_end]
                g_chunk = golden_plain[g_pos:g_end_pos]

                if n_chunk == g_chunk:
                    result.append(_esc(n_chunk))
                else:
                    result.append(_diff_chip(n_chunk, g_chunk))

            pos = overlap_end
            if pos >= ni2:
                op_idx += 1

    # Trailing golden-only insert
    while op_idx < len(opcodes):
        op_tag, ni1, ni2, gj1, gj2 = opcodes[op_idx]
        if op_tag == "replace" and ni1 == ni2 and ni1 == len(normal_plain):
            result.append(_diff_chip("", golden_plain[gj1:gj2]))
        op_idx += 1

    return "".join(result)


def _diff_chip(normal: str, golden: str) -> str:
    parts = []
    if normal:
        parts.append(f'<span class="diff-chip-item diff-normal">{_esc(normal)}</span>')
    if golden:
        parts.append(f'<span class="diff-chip-item diff-golden">{_esc(golden)}</span>')
    return f'<span class="diff-chip">{"".join(parts)}</span>'


# ═══════════════════════════════════════════════════════════════════════════════
# Version-history text diff: old → new, character-level, HTML-aware
# ═══════════════════════════════════════════════════════════════════════════════


def diff_version_text(old_html: str, new_html: str) -> str:
    """Character-level diff between two version's card texts.

    Returns merged HTML with ``<span class="diff-chip">`` wrapping changed
    segments.  Preserves ``<b>/<i>`` tags from *new_html*.  Uses
    ``diff-old`` / ``diff-new`` chip classes (distinct from the golden-text
    diff classes).

    When texts are identical, returns *new_html* unchanged.
    """
    if not old_html:
        old_html = ""
    if not new_html:
        new_html = ""

    old_plain = _strip_tags(old_html)
    new_plain = _strip_tags(new_html)

    if old_plain == new_plain:
        return new_html

    segments = _build_segments(new_html)

    sm = SequenceMatcher(None, old_plain, new_plain)
    opcodes = _merge_short_gaps(sm.get_opcodes())

    result: list[str] = []
    op_idx = 0

    for seg in segments:
        if seg["type"] == "tag":
            result.append(seg["text"])
            continue

        pos = seg["start"]
        seg_end = seg["end"]

        while pos < seg_end:
            # Flush pure-insert opcodes (only in old, not in new) at current pos
            while op_idx < len(opcodes):
                _ot, on1, on2, oj1, oj2 = opcodes[op_idx]
                if not (oj1 == oj2 == pos):
                    break
                chip = _version_diff_chip(old_plain[on1:on2], "")
                result.append(chip)
                op_idx += 1

            if op_idx >= len(opcodes):
                result.append(_esc(seg["text"][pos - seg["start"]:]))
                pos = seg_end
                break

            op_tag, oi1, oi2, nj1, nj2 = opcodes[op_idx]

            if nj2 <= pos:
                op_idx += 1
                continue

            if nj1 > pos:
                gap_end = min(seg_end, nj1)
                result.append(_esc(new_plain[pos:gap_end]))
                pos = gap_end
                continue

            overlap_end = min(seg_end, nj2)

            if op_tag == "equal":
                result.append(_esc(new_plain[pos:overlap_end]))
            else:
                o_len = oi2 - oi1
                n_len = nj2 - nj1
                if n_len > 0:
                    o_pos = oi1 + int((pos - nj1) / n_len * o_len)
                    o_end_pos = oi1 + int((overlap_end - nj1) / n_len * o_len)
                else:
                    o_pos = oi1
                    o_end_pos = oi2

                o_chunk = old_plain[o_pos:o_end_pos]
                n_chunk = new_plain[pos:overlap_end]

                if o_chunk == n_chunk:
                    result.append(_esc(n_chunk))
                else:
                    result.append(_version_diff_chip(o_chunk, n_chunk))

            pos = overlap_end
            if pos >= nj2:
                op_idx += 1

    # Trailing old-only text
    while op_idx < len(opcodes):
        _ot, oi1, oi2, nj1, nj2 = opcodes[op_idx]
        if opcodes[op_idx][0] == "replace" and nj1 == nj2 and nj1 == len(new_plain):
            result.append(_version_diff_chip(old_plain[oi1:oi2], ""))
        op_idx += 1

    return "".join(result)


def _version_diff_chip(old: str, new: str) -> str:
    parts: list[str] = []
    if old:
        parts.append(f'<span class="diff-chip-item diff-old">{_esc(old)}</span>')
    if new:
        parts.append(f'<span class="diff-chip-item diff-new">{_esc(new)}</span>')
    return f'<span class="diff-chip">{"".join(parts)}</span>'
