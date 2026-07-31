"""Tests for search API helper functions — input normalization + classify."""

import pytest
from src.server.api.search import (
    _classify,
    _find_colon,
    _normalize_input,
    _split_inner,
)


# ── _normalize_input ────────────────────────────────────────────────────


def test_normalize_string_matrix():
    texts, enabled = _normalize_input([["火球"], ["费用:>5", "稀有度:传说"]])
    assert texts == [["火球"], ["费用:>5", "稀有度:传说"]]
    assert enabled == [[True], [True, True]]


def test_normalize_dict_format():
    inp = [[{"text": "火球", "enabled": True}, {"text": "费用:>5", "enabled": False}]]
    texts, enabled = _normalize_input(inp)
    assert texts == [["火球", "费用:>5"]]
    assert enabled == [[True, False]]


def test_normalize_dict_defaults_enabled():
    texts, enabled = _normalize_input([[{"text": "火球"}]])
    assert texts == [["火球"]]
    assert enabled == [[True]]


def test_normalize_mixed_types():
    inp = [["火球", {"text": "费用:>5", "enabled": False}]]
    texts, enabled = _normalize_input(inp)
    assert texts == [["火球", "费用:>5"]]
    assert enabled == [[True, False]]


def test_normalize_empty():
    texts, enabled = _normalize_input([])
    assert texts == []
    assert enabled == []


# ── _find_colon ─────────────────────────────────────────────────────────


def test_find_colon_basic():
    assert _find_colon("费用:>5") == 2


def test_find_colon_fullwidth():
    assert _find_colon("费用：>5") == 2  # U+FF1A


def test_find_colon_quoted_skipped():
    # colon inside quotes is not the top-level colon
    assert _find_colon('"费用:>5"') == -1


def test_find_colon_scope_skipped():
    # colon inside 「」 is skipped; no colon before 「 → -1
    assert _find_colon("字段「含:冒号」") == -1

def test_find_colon_before_scope():
    # colon before 「 is the real separator — colon inside scope skipped
    assert _find_colon("费用:「文本:内容」") == 2


def test_find_colon_no_colon():
    assert _find_colon("火球") == -1


def test_find_colon_first_colon():
    assert _find_colon("a:=b") == 1


# ── _split_inner ────────────────────────────────────────────────────────


def test_split_inner_space_or():
    result = _split_inner("鱼人 野兽")
    assert result == [["鱼人"], ["野兽"]]


def test_split_inner_and():
    result = _split_inner("鱼人&野兽")
    assert result == [["鱼人", "野兽"]]


def test_split_inner_mixed():
    result = _split_inner("鱼人 野兽&元素")
    assert result == [["鱼人"], ["野兽", "元素"]]


def test_split_inner_quoted_protected():
    result = _split_inner('"鱼人 野兽"')
    assert result == [['"鱼人 野兽"']]


def test_split_inner_empty():
    assert _split_inner("") == []


def test_split_inner_single():
    assert _split_inner("鱼人") == [["鱼人"]]


# ── _classify ───────────────────────────────────────────────────────────


def test_classify_fulltext():
    unit = _classify("火球")
    assert unit == {"kind": "fulltext", "value": "火球"}


def test_classify_field():
    unit = _classify("费用:>5")
    assert unit == {"kind": "field", "field": "费用", "value": ">5"}


def test_classify_scope():
    unit = _classify("种族:「鱼人 野兽」")
    assert unit["kind"] == "scope"
    assert unit["field"] == "种族"
    assert unit["prefix"] == ""
    assert unit["inner"]["or_groups"] == [["鱼人"], ["野兽"]]


def test_classify_scope_with_prefix():
    unit = _classify("费用:!「法师 牧师」")
    assert unit["kind"] == "scope"
    assert unit["field"] == "费用"
    assert unit["prefix"] == "!"
    assert unit["inner"]["or_groups"] == [["法师"], ["牧师"]]


def test_classify_error_no_field():
    unit = _classify(":")
    assert unit["kind"] == "error"
    assert unit["reason"] == "缺少字段名"


def test_classify_error_unclosed_scope():
    unit = _classify("字段:「未闭合")
    assert unit["kind"] == "error"
    assert unit["reason"] == "「未闭合"


def test_classify_error_nested_scope():
    unit = _classify("字段:「外「内」外」")
    assert unit["kind"] == "error"
    assert unit["reason"] == "嵌套的「"
