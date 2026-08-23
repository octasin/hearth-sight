"""text_diff——金卡/版本历史的字符级 diff 引擎（纯函数）。

意图源: docs/specs/web/card_details/spec.md §字符级 diff（diff_version_text
保留 new 版 <b>/<i>、chip 结构、diff-old/diff-new vs diff-normal/diff-golden
两套 class、guid 跳过由 history 侧管）+ text_diff.py 模块 docstring。
legacy 的 diff_html_text（api.py 卡牌详情金卡对比、table_search.py 两个消费
者）零覆盖——本版补齐。
"""

import pytest

from src.server.api.text_diff import (
    diff_texts,
    diff_html_text,
    diff_version_text,
    _merge_short_gaps,
    _esc,
)


# ── _esc ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("raw,escaped", [
    ("", ""),
    ("hello世界", "hello世界"),                       # 无特殊字符
    ("a&b", "a&amp;b"),
    ("a<b", "a&lt;b"),
    ("a>b", "a&gt;b"),
    ("<b>&</b>", "&lt;b&gt;&amp;&lt;/b&gt;"),
])
def test_esc(raw, escaped):
    assert _esc(raw) == escaped


# ── _merge_short_gaps ─────────────────────────────────────────────────────


def test_merge_short_equal_merged():
    """≤2 字符 equal 夹在两个差异之间 → 合并为单个 replace。"""
    result = _merge_short_gaps([
        ("replace", 0, 1, 0, 1),
        ("equal", 1, 3, 1, 3),
        ("replace", 3, 4, 3, 4),
    ])
    assert result == [("replace", 0, 4, 0, 4)]


def test_merge_short_equal_no_following_diff_kept():
    """短 equal 后无差异 → equal 保留。"""
    result = _merge_short_gaps([
        ("replace", 0, 1, 0, 1),
        ("equal", 1, 3, 1, 3),
    ])
    assert result == [("replace", 0, 1, 0, 1), ("equal", 1, 3, 1, 3)]


def test_merge_long_equal_not_merged():
    """>2 字符 equal → 不合并。"""
    result = _merge_short_gaps([
        ("replace", 0, 2, 0, 2),
        ("equal", 2, 6, 2, 6),
        ("replace", 6, 8, 6, 8),
    ])
    assert [r[0] for r in result] == ["replace", "equal", "replace"]


def test_merge_consecutive_diffs():
    """相邻差异段（无 equal 分隔）直接合并。"""
    result = _merge_short_gaps([
        ("replace", 0, 1, 0, 1),
        ("delete", 1, 3, 1, 1),
    ])
    assert result == [("replace", 0, 3, 0, 1)]


def test_merge_passthrough():
    assert _merge_short_gaps([]) == []
    assert _merge_short_gaps([("equal", 0, 5, 0, 5)]) == [("equal", 0, 5, 0, 5)]


# ── diff_texts（金卡纯文本 diff，diff-normal/diff-golden）────────────────


def test_diff_texts_passthrough_cases():
    """golden 空/None 或与 normal 相同 → normal 原样返回（无标记）。"""
    assert diff_texts("火球术", None) == "火球术"
    assert diff_texts("火球术", "") == "火球术"
    assert diff_texts(None, None) == ""
    assert diff_texts("造成6点伤害", "造成6点伤害") == "造成6点伤害"


def test_diff_texts_replace():
    result = diff_texts("造成6点伤害", "造成4点伤害")
    assert result.count('<span class="diff-chip">') == 1
    assert '<span class="diff-chip-item diff-normal">6</span>' in result
    assert '<span class="diff-chip-item diff-golden">4</span>' in result
    assert result.startswith("造成") and result.endswith("伤害")


def test_diff_texts_insert_only_golden_chip():
    result = diff_texts("火球", "火球术")
    assert result.count('<span class="diff-chip">') == 1
    assert '<span class="diff-chip-item diff-golden">术</span>' in result
    assert "diff-normal" not in result


def test_diff_texts_delete_only_normal_chip():
    result = diff_texts("火球术", "火球")
    assert '<span class="diff-chip-item diff-normal">术</span>' in result
    assert "diff-golden" not in result


def test_diff_texts_empty_normal():
    result = diff_texts("", "abc")
    assert '<span class="diff-chip-item diff-golden">abc</span>' in result


def test_diff_texts_short_equal_merged_into_one_chip():
    """docstring 判例："1张" vs "2张 "——中间 1 字符 equal 被吞并，单 chip。"""
    result = diff_texts("造成1张伤害", "造成2张 伤害")
    assert result.count('<span class="diff-chip">') == 1
    assert '<span class="diff-chip-item diff-normal">1张</span>' in result
    assert '<span class="diff-chip-item diff-golden">2张 </span>' in result


def test_diff_texts_escaped_inside_chips():
    result = diff_texts("a<1", "a>1")
    assert "&lt;" in result and "&gt;" in result and "1" in result


# ── diff_html_text（金卡 HTML-aware diff，保留 normal 的 <b>/<i>）────────


def test_diff_html_text_passthrough_cases():
    """golden plain 空 或 plain 相同 → normal_html 原样（标签保留、不转义）。"""
    assert diff_html_text("<b>战吼</b>", None) == "<b>战吼</b>"
    assert diff_html_text("<b>战吼</b>", "") == "<b>战吼</b>"
    assert diff_html_text(None, None) == ""
    # plain 相同（tag 差异不影响）→ normal 原样
    assert diff_html_text("<b>造成2点伤害</b>", "<i>造成2点伤害</i>") == "<b>造成2点伤害</b>"


def test_diff_html_text_replaces_text_keeps_tags():
    """文本差异 → chip；normal 的 <b> 标签保留在输出。"""
    result = diff_html_text("<b>造成2</b>点伤害", "造成4点伤害")
    assert result.startswith("<b>")
    assert "</b>" in result
    assert '<span class="diff-chip-item diff-normal">2</span>' in result
    assert '<span class="diff-chip-item diff-golden">4</span>' in result


def test_diff_html_text_golden_insert_only():
    result = diff_html_text(None, "战吼")
    assert '<span class="diff-chip-item diff-golden">战吼</span>' in result
    assert "diff-normal" not in result


# ── diff_version_text（版本历史 diff，保留 new 的 <b>/<i>、diff-old/new）─


def test_version_diff_passthrough_cases():
    """old==new（去 tag 后）→ new_html 原样。"""
    assert diff_version_text("火球术", "火球术") == "火球术"
    assert diff_version_text("造成3点伤害", "造成<b>3</b>点伤害") == "造成<b>3</b>点伤害"


def test_version_diff_single_char_replace():
    result = diff_version_text("造成3点伤害", "造成5点伤害")
    assert result.count('<span class="diff-chip">') == 1
    assert '<span class="diff-chip-item diff-old">3</span>' in result
    assert '<span class="diff-chip-item diff-new">5</span>' in result


def test_version_diff_insert_and_delete_only():
    insert = diff_version_text("", "战吼")
    assert '<span class="diff-chip-item diff-new">战吼</span>' in insert
    assert "diff-old" not in insert

    delete = diff_version_text("战吼", "")
    assert '<span class="diff-chip-item diff-old">战吼</span>' in delete
    assert "diff-new" not in delete


def test_version_diff_tags_from_new_preserved():
    """spec：保留 new 版的 <b>/<i>——old 版标签不进输出。"""
    result = diff_version_text("造成<b>3</b>点伤害", "造成<b>5</b>点伤害")
    assert result.count("<b>") == 1
    assert result.count("</b>") == 1
    assert "diff-old" in result and "diff-new" in result


def test_version_diff_none_inputs():
    result = diff_version_text(None, "火球术")
    assert '<span class="diff-chip-item diff-new">火球术</span>' in result


def test_version_diff_escaping():
    """非 <b>/<i> 的尖括号按文本处理：公共 < > 转义输出，差异段进 chip。"""
    result = diff_version_text("<test>", "<changed>")
    assert result == (
        '&lt;<span class="diff-chip">'
        '<span class="diff-chip-item diff-old">test</span>'
        '<span class="diff-chip-item diff-new">changed</span>'
        '</span>&gt;'
    )
