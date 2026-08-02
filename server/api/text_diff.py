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
