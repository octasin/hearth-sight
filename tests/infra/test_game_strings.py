"""game_strings——GameStrings.cs 的 Map 解析。

意图源: docs/specs/infra/game_strings/spec.md（load_map 定位 Map 声明提取
{enum_name: GLOBAL_KEY}，key 不含类型前缀）。legacy 的 discover_maps（tag_enum/
tag_registry 两个 pipeline step 的承重入口，spec 点名 fatal 场景）零覆盖——
本版补齐；重复的 cached_property 手动清除收敛为 helper。
"""

from unittest.mock import patch

import pytest

from src.infra.game_strings import GameStringsModule
import src.infra.game_strings as game_strings_mod


def _setup_source(root, source):
    d = root / "artifacts" / "full_cs"
    d.mkdir(parents=True)
    (d / "GameStrings.cs").write_text(source, encoding="utf-8")


def _with_source(tmp_path, source):
    """构造以 tmp 为仓根的模块上下文（_source 惰性读取 paths.root()）。"""
    if source is not None:
        _setup_source(tmp_path, source)
    m = GameStringsModule()
    return m, patch.object(game_strings_mod.paths, "root", return_value=tmp_path)


class TestLoadMap:
    def test_parses_entries_without_type_prefix(self, tmp_path):
        """spec：key 为枚举值名（BASIC 而非 TAG_CARD_SET.BASIC）。"""
        source = '''
        public static readonly Map<string, string> s_cardSetNames = new Map<string, string>
        {
            {TAG_CARD_SET.BASIC, "BASIC_NAME"},
            {TAG_CARD_SET.CLASSIC, "CLASSIC_NAME"},
        };
        '''
        m, env = _with_source(tmp_path, source)
        with env:
            result = m.load_map("s_cardSetNames")
        assert result == {"BASIC": "BASIC_NAME", "CLASSIC": "CLASSIC_NAME"}

    def test_error_when_source_missing(self, tmp_path):
        m, env = _with_source(tmp_path, None)
        with env:
            result = m.load_map("s_cardSetNames")
        assert m.is_error(result)
        assert "not found" in m.error_message(result)

    def test_error_when_map_not_found(self, tmp_path):
        m, env = _with_source(tmp_path, "public class GameStrings { }")
        with env:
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
        m, env = _with_source(tmp_path, source)
        with env:
            result = m.load_map("s_testMap")
        assert result == {"SIMPLE": "plain", "NESTED": "{nested value}"}


class TestDiscoverMaps:
    def test_discovers_variant_to_enum_class(self, tmp_path):
        """spec（tag_enum）：产出 {variant_name: enum_class}，含嵌套类型。"""
        source = '''
        public static readonly Map<TAG_RACE, string> s_raceNames = new Map<TAG_RACE, string> { };
        public static readonly Map<RewardItem.UnlockableGameMode, string> s_gameModeNames = new Map<string, string> { };
        '''
        m, env = _with_source(tmp_path, source)
        with env:
            result = m.discover_maps()
        assert result == {
            "s_raceNames": "TAG_RACE",
            "s_gameModeNames": "RewardItem.UnlockableGameMode",
        }

    def test_error_when_no_maps(self, tmp_path):
        m, env = _with_source(tmp_path, "public class Empty { }")
        with env:
            result = m.discover_maps()
        assert m.is_error(result)

    def test_error_when_source_missing(self, tmp_path):
        m, env = _with_source(tmp_path, None)
        with env:
            result = m.discover_maps()
        assert m.is_error(result)


class TestIsAvailable:
    def test_true_when_source_loaded(self, tmp_path):
        m, env = _with_source(tmp_path, "public static readonly Map<A, string> x = new Map<A, string>;")
        with env:
            assert m.is_available() is True

    def test_false_when_source_missing(self, tmp_path):
        m, env = _with_source(tmp_path, None)
        with env:
            assert m.is_available() is False
