"""Tests for strings — locale TSV text loading."""

from pathlib import Path
from unittest.mock import patch

import pytest

from src.infra.strings import StringsModule
import src.infra.strings as strings_mod


def _setup_strings(game_path: Path, locale: str, name: str, content: str):
    d = game_path / "Strings" / locale
    d.mkdir(parents=True)
    (d / f"{name}.txt").write_text(content, encoding="utf-8")


class TestLoad:
    def test_returns_dict(self, tmp_path):
        _setup_strings(
            tmp_path, "zhCN", "GLOBAL",
            "TAG1\t文本1\nTAG2\t文本2\n",
        )
        m = StringsModule()
        with patch.object(strings_mod.paths, "game", return_value=tmp_path):
            result = m.load("zhCN", "GLOBAL")

        assert isinstance(result, dict)
        assert result == {"TAG1": "文本1", "TAG2": "文本2"}

    def test_skips_short_rows(self, tmp_path):
        _setup_strings(
            tmp_path, "zhCN", "GLOBAL",
            "TAG1\t文本1\nSHORT\nTAG3\t文本3\n",
        )
        m = StringsModule()
        with patch.object(strings_mod.paths, "game", return_value=tmp_path):
            result = m.load("zhCN", "GLOBAL")

        assert "SHORT" not in result
        assert len(result) == 2

    def test_handles_three_column_rows(self, tmp_path):
        _setup_strings(
            tmp_path, "zhCN", "GLOBAL",
            "TAG1\t文本1\t注释1\n",
        )
        m = StringsModule()
        with patch.object(strings_mod.paths, "game", return_value=tmp_path):
            result = m.load("zhCN", "GLOBAL")

        assert result == {"TAG1": "文本1"}

    def test_error_when_file_missing(self, tmp_path):
        m = StringsModule()
        with patch.object(strings_mod.paths, "game", return_value=tmp_path):
            result = m.load("zhCN", "GLOBAL")
        assert m.is_error(result)

    def test_different_locales_independent(self, tmp_path):
        _setup_strings(tmp_path, "zhCN", "GLOBAL", "TAG1\t中文\n")
        _setup_strings(tmp_path, "enUS", "GLOBAL", "TAG1\tEnglish\n")

        m = StringsModule()
        with patch.object(strings_mod.paths, "game", return_value=tmp_path):
            zh = m.load("zhCN", "GLOBAL")
            en = m.load("enUS", "GLOBAL")

        assert zh["TAG1"] == "中文"
        assert en["TAG1"] == "English"


class TestCaching:
    def test_second_call_uses_cache(self, tmp_path):
        _setup_strings(tmp_path, "zhCN", "GLOBAL", "TAG1\t文本1\n")

        m = StringsModule()
        with patch.object(strings_mod.paths, "game", return_value=tmp_path):
            result1 = m.load("zhCN", "GLOBAL")
            # Modify the file — cached result should be unchanged
            (tmp_path / "Strings" / "zhCN" / "GLOBAL.txt").write_text(
                "TAG1\tCHANGED\n", encoding="utf-8"
            )
            result2 = m.load("zhCN", "GLOBAL")

        assert result1 == result2
        assert result1["TAG1"] == "文本1"
