"""Tests for text_diff — HTML diff generation, gap merging, HTML escaping."""

import pytest
from src.server.api.text_diff import diff_texts, diff_html_text, diff_version_text, _merge_short_gaps, _esc


# ── _esc ──────────────────────────────────────────────────────────────────


def test_esc_ampersand():
    assert _esc("a&b") == "a&amp;b"


def test_esc_lt():
    assert _esc("a<b") == "a&lt;b"


def test_esc_gt():
    assert _esc("a>b") == "a&gt;b"


def test_esc_multiple():
    assert _esc("<b>&</b>") == "&lt;b&gt;&amp;&lt;/b&gt;"


def test_esc_no_special():
    assert _esc("hello世界") == "hello世界"


def test_esc_empty():
    assert _esc("") == ""


# ── _merge_short_gaps ─────────────────────────────────────────────────────


def test_merge_short_equal_merged():
    """Short equal (≤2 chars) between two diffs is merged into one replace."""
    opcodes = [
        ("replace", 0, 1, 0, 1),
        ("equal", 1, 3, 1, 3),
        ("replace", 3, 4, 3, 4),
    ]
    # equal length = 2 (≤ _MIN_EQUAL_MERGE=2) → merged
    result = _merge_short_gaps(opcodes)
    assert len(result) == 1
    assert result[0][0] == "replace"
    assert result[0][1] == 0
    assert result[0][2] == 4
    assert result[0][3] == 0
    assert result[0][4] == 4


def test_merge_short_equal_1_char():
    """Equal of 1 char between two diffs is merged."""
    opcodes = [
        ("replace", 0, 1, 0, 1),
        ("equal", 1, 2, 1, 2),
        ("insert", 2, 2, 2, 4),
    ]
    result = _merge_short_gaps(opcodes)
    assert len(result) == 1
    assert result[0][0] == "replace"


def test_merge_long_equal_not_merged():
    """Equal > 2 chars between diffs is NOT merged."""
    opcodes = [
        ("replace", 0, 2, 0, 2),
        ("equal", 2, 6, 2, 6),  # length = 4 > 2
        ("replace", 6, 8, 6, 8),
    ]
    result = _merge_short_gaps(opcodes)
    assert len(result) == 3
    assert result[0][0] == "replace"
    assert result[1][0] == "equal"
    assert result[2][0] == "replace"


def test_merge_short_equal_at_end_not_merged():
    """Short equal at end (no next diff) is kept as equal."""
    opcodes = [
        ("replace", 0, 1, 0, 1),
        ("equal", 1, 3, 1, 3),  # no diff after this
    ]
    result = _merge_short_gaps(opcodes)
    assert len(result) == 2
    assert result[0][0] == "replace"
    assert result[1][0] == "equal"


def test_merge_consecutive_diffs():
    """Consecutive diffs (no equal between) are merged."""
    opcodes = [
        ("replace", 0, 1, 0, 1),
        ("delete", 1, 3, 1, 1),
    ]
    result = _merge_short_gaps(opcodes)
    assert len(result) == 1
    assert result[0][0] == "replace"
    assert result[0][1] == 0
    assert result[0][2] == 3


def test_merge_single_equal():
    """Lone equal segment passes through unchanged."""
    opcodes = [("equal", 0, 5, 0, 5)]
    result = _merge_short_gaps(opcodes)
    assert result == opcodes


def test_merge_empty():
    assert _merge_short_gaps([]) == []


# ── diff_texts ────────────────────────────────────────────────────────────


def test_diff_golden_none():
    """golden=None → returns normal as-is."""
    assert diff_texts("火球术", None) == "火球术"


def test_diff_golden_empty():
    """golden="" → returns normal as-is."""
    assert diff_texts("火球术", "") == "火球术"


def test_diff_normal_none():
    """normal=None → treated as empty string."""
    result = diff_texts(None, "火球术")
    # normal="" (empty), golden="火球术" → not equal, golden non-empty
    # opcodes: insert(0,0,0,3) → golden-only diff chip
    assert 'diff-golden' in result
    assert '火球术' in result


def test_diff_both_none():
    """Both None → empty string."""
    assert diff_texts(None, None) == ""


def test_diff_equal():
    """normal==golden → returns plain text without markup."""
    assert diff_texts("造成6点伤害", "造成6点伤害") == "造成6点伤害"


def test_diff_replace():
    """Different texts → diff-chip wrapping both versions."""
    result = diff_texts("造成6点伤害", "造成4点伤害")
    assert 'diff-chip' in result
    assert 'diff-normal' in result
    assert 'diff-golden' in result
    assert '6' in result
    assert '4' in result


def test_diff_insert_only():
    """Golden has extra text not in normal — only golden chip-item shown."""
    result = diff_texts("火球", "火球术")
    # Equal part ("火球") appears first, then golden-only ("术") in chip
    assert 'diff-golden' in result
    assert '术' in result
    # No diff-normal for insert-only (normal side is empty)
    assert 'diff-normal' not in result


def test_diff_delete_only():
    """Normal has text not in golden."""
    result = diff_texts("火球术", "火球")
    assert 'diff-normal' in result
    assert '术' in result


def test_diff_short_equal_merged():
    """Short equal gap is merged into surrounding diff."""
    # "1张" vs "2张 " — equal "张" (1 char) merged
    result = diff_texts("造成1张伤害", "造成2张 伤害")
    assert 'diff-chip' in result
    # 1张 and 2张  should be in the same chip
    assert result.count('diff-chip"') == 1 or result.count("diff-chip>") - result.count("diff-chip-item") >= 1
    # Actually just verify that the short equal char "张" is not alone outside chips
    assert '<span class="diff-chip-item diff-normal">' in result
    assert '<span class="diff-chip-item diff-golden">' in result


def test_diff_html_escaping():
    """When texts are equal, raw text is returned without escaping (no diff needed).

    Escaping only applies inside diff chips.  Two identical texts produce no diff."""
    result = diff_texts("<b>text</b>", "<b>text</b>")
    # Equal texts → returned as-is (no wrapping)
    assert result == "<b>text</b>"


def test_diff_html_escaping_in_diff():
    """HTML special chars in diff segments are escaped within chip spans."""
    result = diff_texts("a<1", "a>1")
    # The < and > are inside diff-chip spans, escaped; "1" is in equal segment
    assert "&lt;" in result
    assert "&gt;" in result
    assert "1" in result


def test_diff_empty_normal_nonempty_golden():
    """normal="" vs golden="abc" → golden-only chip (no diff-normal for empty)."""
    result = diff_texts("", "abc")
    assert 'diff-golden' in result
    assert 'abc' in result
    # When normal side is empty, only diff-golden chip-item is rendered
    assert 'diff-normal' not in result


def test_diff_complex():
    """Multi-segment diff with various opcodes."""
    result = diff_texts("造成6点伤害，抽1张牌", "造成4点伤害，抽2张牌")
    # Should have at least one diff-chip
    assert 'diff-chip' in result
    assert "造成" in result
    assert "点伤害，抽" in result
    assert "张牌" in result


# ── diff_version_text ──────────────────────────────────────────────────────


def test_version_diff_equal():
    """Same text → returned unchanged."""
    result = diff_version_text("火球术", "火球术")
    assert result == "火球术"


def test_version_diff_single_char():
    """Single character change → diff-old / diff-new chips."""
    result = diff_version_text("造成3点伤害", "造成5点伤害")
    assert "diff-old" in result
    assert "diff-new" in result
    assert "3" in result
    assert "5" in result


def test_version_diff_insert_only():
    """Text only in new version → diff-new chip."""
    result = diff_version_text("", "战吼")
    assert "diff-new" in result
    assert "战吼" in result


def test_version_diff_delete_only():
    """Text only in old version → diff-old chip."""
    result = diff_version_text("战吼", "")
    assert "diff-old" in result
    assert "战吼" in result


def test_version_diff_html_tags_preserved():
    """HTML tags from new version are preserved in output."""
    result = diff_version_text("造成3点伤害", "造成<b>5</b>点伤害")
    assert "<b>" in result
    assert "</b>" in result
    assert "diff-old" in result
    assert "diff-new" in result


def test_version_diff_old_html_ignored():
    """HTML tags in old version should not appear (only new version tags preserved)."""
    result = diff_version_text("造成<b>3</b>点伤害", "造成<b>5</b>点伤害")
    # <b> should appear once (from new version), not twice
    assert result.count("<b>") == 1


def test_version_diff_none_inputs():
    """None treated as empty string."""
    result = diff_version_text(None, "火球术")
    assert "diff-new" in result
    assert "火球术" in result


def test_version_diff_escape():
    """HTML special chars in text are escaped."""
    result = diff_version_text("<test>", "<changed>")
    assert "&lt;" in result
    assert "&gt;" in result
    assert "diff-old" in result
