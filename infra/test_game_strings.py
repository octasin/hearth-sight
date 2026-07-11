"""Tests for game_strings — C# Map parsing from GameStrings.cs."""

from unittest.mock import patch

import pytest

from src.infra.game_strings import GameStringsModule
import src.infra.game_strings as game_strings_mod


def _setup_source(root, source):
    d = root / "artifacts" / "full_cs"
    d.mkdir(parents=True)
    (d / "GameStrings.cs").write_text(source, encoding="utf-8")


class TestLoadMap:
    def test_returns_dict(self, tmp_path):
        source = '''
        public static readonly Map<string, string> s_cardSetNames = new Map<string, string>
        {
            {TAG_CARD_SET.BASIC, "BASIC_NAME"},
            {TAG_CARD_SET.CLASSIC, "CLASSIC_NAME"},
        };
        '''
        _setup_source(tmp_path, source)
        m = GameStringsModule()
        with patch.object(game_strings_mod.paths, "root", return_value=tmp_path):
            # Clear cached property
            if "_source" in m.__dict__:
                del m.__dict__["_source"]
            result = m.load_map("s_cardSetNames")

        assert result == {"BASIC": "BASIC_NAME", "CLASSIC": "CLASSIC_NAME"}

    def test_error_when_source_missing(self, tmp_path):
        m = GameStringsModule()
        with patch.object(game_strings_mod.paths, "root", return_value=tmp_path):
            if "_source" in m.__dict__:
                del m.__dict__["_source"]
            result = m.load_map("s_cardSetNames")
        assert m.is_error(result)

    def test_error_when_map_not_found(self, tmp_path):
        source = "public class GameStrings { }"
        _setup_source(tmp_path, source)
        m = GameStringsModule()
        with patch.object(game_strings_mod.paths, "root", return_value=tmp_path):
            if "_source" in m.__dict__:
                del m.__dict__["_source"]
            result = m.load_map("s_nonExistent")
        assert m.is_error(result)

    def test_handles_nested_braces_in_values(self, tmp_path):
        source = '''
        public static readonly Map<string, string> s_testMap = new Map<string, string>
        {
            {TAG.SIMPLE, "plain"},
            {TAG.NESTED, "{nested value}"},
        };
        '''
        _setup_source(tmp_path, source)
        m = GameStringsModule()
        with patch.object(game_strings_mod.paths, "root", return_value=tmp_path):
            if "_source" in m.__dict__:
                del m.__dict__["_source"]
            result = m.load_map("s_testMap")

        assert result == {"SIMPLE": "plain", "NESTED": "{nested value}"}
