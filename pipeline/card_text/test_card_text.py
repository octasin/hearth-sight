"""Tests for card_text pipeline — text utilities."""

import pytest

from src.pipeline.card_text.main import strip_html_tags, brace_escape
from src.pipeline.card_text._report import count_source_files


class TestStripHtmlTags:
    def test_removes_bold_tags(self):
        assert strip_html_tags("<b>hello</b> world") == "hello world"

    def test_removes_italic_tags(self):
        assert strip_html_tags("<i>text</i>") == "text"

    def test_no_tags_passes_through(self):
        assert strip_html_tags("plain text") == "plain text"

    def test_empty_string(self):
        assert strip_html_tags("") == ""


class TestBraceEscape:
    def test_escapes_named_braces(self):
        assert brace_escape("{某张牌}") == "{{某张牌}}"

    def test_leaves_numeric_braces_unchanged(self):
        assert brace_escape("{0}/{1}") == "{0}/{1}"

    def test_mixed_braces(self):
        result = brace_escape("{某张牌} costs {0}")
        assert result == "{{某张牌}} costs {0}"


class TestCountSourceFiles:
    def test_counts_all_files_in_stat(self):
        stat = """
 M renderer/builders.py
 M renderer/parser.py
"""
        assert count_source_files(stat) == 2

    def test_empty_stat_returns_zero(self):
        assert count_source_files("") == 0
        assert count_source_files("  \n") == 0
