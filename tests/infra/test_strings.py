"""strings——游戏目录 TSV 文本加载。

意图源: docs/specs/infra/strings/spec.md（load(locale, name) 读
<install>/Strings/<locale>/<name>.txt，解析 {TAG: TEXT}；lru 缓存）。
legacy 覆盖好（短行跳过/三列取前两列/缺文件哨兵/locale 独立/缓存），
docstring 补意图源标注。
"""

from unittest.mock import patch

import pytest

from src.infra.strings import StringsModule
import src.infra.strings as strings_mod


def _setup_strings(game_path, locale, name, content):
    d = game_path / "Strings" / locale
    d.mkdir(parents=True)
    (d / f"{name}.txt").write_text(content, encoding="utf-8")


def _with_game(tmp_path):
    m = StringsModule()
    return m, patch.object(strings_mod.paths, "game", return_value=tmp_path)


class TestLoad:
    def test_parses_tag_text_pairs(self, tmp_path):
        _setup_strings(tmp_path, "zhCN", "GLOBAL", "TAG1\t文本1\nTAG2\t文本2\n")
        m, env = _with_game(tmp_path)
        with env:
            result = m.load("zhCN", "GLOBAL")
        assert result == {"TAG1": "文本1", "TAG2": "文本2"}

    def test_skips_short_rows(self, tmp_path):
        """无制表符的行（表头/注释/残行）跳过。"""
        _setup_strings(tmp_path, "zhCN", "GLOBAL", "TAG1\t文本1\nSHORT\nTAG3\t文本3\n")
        m, env = _with_game(tmp_path)
        with env:
            result = m.load("zhCN", "GLOBAL")
        assert result == {"TAG1": "文本1", "TAG3": "文本3"}

    def test_takes_first_two_columns(self, tmp_path):
        """三列行（TAG\tTEXT\t注释）取前两列。"""
        _setup_strings(tmp_path, "zhCN", "GLOBAL", "TAG1\t文本1\t注释1\n")
        m, env = _with_game(tmp_path)
        with env:
            result = m.load("zhCN", "GLOBAL")
        assert result == {"TAG1": "文本1"}

    def test_error_when_file_missing(self, tmp_path):
        m, env = _with_game(tmp_path)
        with env:
            result = m.load("zhCN", "GLOBAL")
        assert m.is_error(result)

    def test_locales_independent(self, tmp_path):
        _setup_strings(tmp_path, "zhCN", "GLOBAL", "TAG1\t中文\n")
        _setup_strings(tmp_path, "enUS", "GLOBAL", "TAG1\tEnglish\n")
        m, env = _with_game(tmp_path)
        with env:
            zh = m.load("zhCN", "GLOBAL")
            en = m.load("enUS", "GLOBAL")
        assert zh == {"TAG1": "中文"}
        assert en == {"TAG1": "English"}


class TestCaching:
    def test_second_call_uses_cache(self, tmp_path):
        """lru_cache：加载后改文件，二次调用返回缓存值。"""
        _setup_strings(tmp_path, "zhCN", "GLOBAL", "TAG1\t文本1\n")
        m, env = _with_game(tmp_path)
        with env:
            result1 = m.load("zhCN", "GLOBAL")
            (tmp_path / "Strings" / "zhCN" / "GLOBAL.txt").write_text(
                "TAG1\tCHANGED\n", encoding="utf-8")
            result2 = m.load("zhCN", "GLOBAL")
        assert result1 == result2 == {"TAG1": "文本1"}
