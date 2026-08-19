"""Tests for enum_extractor — DLL enum value extraction."""

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.infra.enum_extractor import EnumExtractorModule
import src.infra.enum_extractor as enum_mod


@pytest.fixture
def game_dir(tmp_path):
    managed = tmp_path / "Hearthstone_Data" / "Managed"
    managed.mkdir(parents=True)
    return tmp_path


class TestExtract:
    def test_returns_dict_on_success(self, game_dir):
        m = EnumExtractorModule()
        with (
            patch.object(enum_mod.paths, "game", return_value=game_dir),
            patch.object(enum_mod.paths, "root", return_value=game_dir),
            patch.object(subprocess, "run") as mock_run,
        ):
            (game_dir / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll").write_text("fake dll")
            tools = game_dir / "tools" / "bin" / "enum_extractor"
            tools.mkdir(parents=True)
            (tools / "enum_extractor.exe").write_text("fake exe")
            mock_run.return_value = MagicMock(returncode=0, stdout='{"1": "BASIC", "2": "CLASSIC"}')

            result = m.extract("TAG_CARD_SET")

        assert result == {1: "BASIC", 2: "CLASSIC"}

    def test_error_when_dll_not_found(self, game_dir):
        m = EnumExtractorModule()
        with (
            patch.object(enum_mod.paths, "game", return_value=game_dir),
            patch.object(enum_mod.paths, "root", return_value=game_dir),
        ):
            result = m.extract("TAG_CARD_SET")
        assert m.is_error(result)

    def test_error_when_exe_not_found(self, game_dir):
        m = EnumExtractorModule()
        with (
            patch.object(enum_mod.paths, "game", return_value=game_dir),
            patch.object(enum_mod.paths, "root", return_value=game_dir),
        ):
            (game_dir / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll").write_text("fake dll")
            result = m.extract("TAG_CARD_SET")
        assert m.is_error(result)

    def test_error_when_subprocess_fails(self, game_dir):
        m = EnumExtractorModule()
        with (
            patch.object(enum_mod.paths, "game", return_value=game_dir),
            patch.object(enum_mod.paths, "root", return_value=game_dir),
            patch.object(subprocess, "run") as mock_run,
        ):
            (game_dir / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll").write_text("fake dll")
            tools = game_dir / "tools" / "bin" / "enum_extractor"
            tools.mkdir(parents=True)
            (tools / "enum_extractor.exe").write_text("fake exe")
            mock_run.return_value = MagicMock(returncode=1, stderr="parse error")

            result = m.extract("TAG_CARD_SET")

        assert m.is_error(result)

    def test_error_when_json_parse_fails(self, game_dir):
        m = EnumExtractorModule()
        with (
            patch.object(enum_mod.paths, "game", return_value=game_dir),
            patch.object(enum_mod.paths, "root", return_value=game_dir),
            patch.object(subprocess, "run") as mock_run,
        ):
            (game_dir / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll").write_text("fake dll")
            tools = game_dir / "tools" / "bin" / "enum_extractor"
            tools.mkdir(parents=True)
            (tools / "enum_extractor.exe").write_text("fake exe")
            mock_run.return_value = MagicMock(returncode=0, stdout="not json")

            result = m.extract("TAG_CARD_SET")

        assert m.is_error(result)

    def test_error_when_game_path_fails(self):
        m = EnumExtractorModule()
        with patch.object(enum_mod.paths, "game",
                          return_value=enum_mod.paths._err("no game")):
            result = m.extract("TAG_CARD_SET")
        assert m.is_error(result)

    def test_passes_nested_type_name_to_exe(self, game_dir):
        """Nested type name dot-separated, passed as-is to the exe."""
        m = EnumExtractorModule()
        with (
            patch.object(enum_mod.paths, "game", return_value=game_dir),
            patch.object(enum_mod.paths, "root", return_value=game_dir),
            patch.object(subprocess, "run") as mock_run,
        ):
            (game_dir / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll").write_text("fake dll")
            tools = game_dir / "tools" / "bin" / "enum_extractor"
            tools.mkdir(parents=True)
            (tools / "enum_extractor.exe").write_text("fake exe")
            mock_run.return_value = MagicMock(returncode=0, stdout='{"4": "NATURE"}')

            m.extract("RewardItem.UnlockableGameMode")

        args = mock_run.call_args[0][0]
        assert args[-1] == "RewardItem.UnlockableGameMode"

    def test_passes_namespace_qualified_name_to_exe(self, game_dir):
        """Namespace-qualified type name passed as-is."""
        m = EnumExtractorModule()
        with (
            patch.object(enum_mod.paths, "game", return_value=game_dir),
            patch.object(enum_mod.paths, "root", return_value=game_dir),
            patch.object(subprocess, "run") as mock_run,
        ):
            (game_dir / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll").write_text("fake dll")
            tools = game_dir / "tools" / "bin" / "enum_extractor"
            tools.mkdir(parents=True)
            (tools / "enum_extractor.exe").write_text("fake exe")
            mock_run.return_value = MagicMock(returncode=0, stdout='{}')

            m.extract("Assets.Card.CardTextBuilderType")

        args = mock_run.call_args[0][0]
        assert args[-1] == "Assets.Card.CardTextBuilderType"
