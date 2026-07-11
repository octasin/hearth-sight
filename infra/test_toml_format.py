"""Tests for toml_format — value formatting used by registry pipelines."""

import pytest

from src.infra.toml_format import escape_str, format_toml_value


class TestEscapeStr:
    def test_backslash(self):
        assert escape_str("a\\b") == "a\\\\b"

    def test_quote(self):
        assert escape_str('a"b') == 'a\\"b'

    def test_no_special_chars(self):
        assert escape_str("hello") == "hello"

    def test_both_escaped(self):
        assert escape_str('a\\"b') == 'a\\\\\\"b'


class TestFormatTomlValue:
    def test_bool_true(self):
        assert format_toml_value(True) == "true"

    def test_bool_false(self):
        assert format_toml_value(False) == "false"

    def test_int(self):
        assert format_toml_value(42) == "42"

    def test_string(self):
        assert format_toml_value("hello") == '"hello"'

    def test_string_with_quote(self):
        assert format_toml_value('say "hi"') == '"say \\"hi\\""'

    def test_list(self):
        assert format_toml_value([1, "a", True]) == '[1, "a", true]'

    def test_empty_list(self):
        assert format_toml_value([]) == "[]"

    def test_nested_list(self):
        assert format_toml_value([1, [2, 3]]) == '[1, [2, 3]]'

    def test_float_falls_back_to_string(self):
        assert format_toml_value(3.14) == '"3.14"'
