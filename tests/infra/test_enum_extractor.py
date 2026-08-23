"""enum_extractor——tools exe 提取 DLL 枚举值。

意图源: docs/specs/infra/enum_extractor/spec.md（调 tools/bin/enum_extractor
exe 从 Assembly-CSharp.dll 提取 {value: name}；类型名含嵌套/命名空间限定
原样透传）。legacy 覆盖好（六分支 + 类型名透传 ×2）；五连 with 样板收敛
为 helper。
"""

import subprocess
from contextlib import ExitStack
from unittest.mock import MagicMock, patch

import pytest

from src.infra.enum_extractor import EnumExtractorModule
import src.infra.enum_extractor as enum_mod


@pytest.fixture
def game_dir(tmp_path):
    managed = tmp_path / "Hearthstone_Data" / "Managed"
    managed.mkdir(parents=True)
    return tmp_path


def _with_dll_exe(game_dir):
    (game_dir / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll").write_text("fake dll")
    tools = game_dir / "tools" / "bin" / "enum_extractor"
    tools.mkdir(parents=True)
    (tools / "enum_extractor.exe").write_text("fake exe")


def _extract(game_dir, type_name, *, with_binaries=True, run_result=None):
    """在隔离的 paths + 可选 subprocess.run 下执行 extract。

    返回 (模块实例, 结果, mock_run|None)；with_binaries=False 模拟
    DLL/exe 缺失场景。
    """
    if with_binaries:
        _with_dll_exe(game_dir)
    m = EnumExtractorModule()
    with ExitStack() as stack:
        stack.enter_context(patch.object(enum_mod.paths, "game", return_value=game_dir))
        stack.enter_context(patch.object(enum_mod.paths, "root", return_value=game_dir))
        mock_run = None
        if run_result is not None:
            mock_run = stack.enter_context(patch.object(subprocess, "run"))
            mock_run.return_value = run_result
        result = m.extract(type_name)
    return m, result, mock_run


class TestExtract:
    def test_returns_dict_on_success(self, game_dir):
        m, result, _ = _extract(
            game_dir, "TAG_CARD_SET",
            run_result=MagicMock(returncode=0, stdout='{"1": "BASIC", "2": "CLASSIC"}'))
        assert result == {1: "BASIC", 2: "CLASSIC"}

    def test_error_when_dll_not_found(self, game_dir):
        m, result, _ = _extract(game_dir, "TAG_CARD_SET", with_binaries=False)
        assert m.is_error(result)

    def test_error_when_exe_not_found(self, game_dir):
        # DLL 在、exe 不在
        (game_dir / "Hearthstone_Data" / "Managed" / "Assembly-CSharp.dll").write_text("fake dll")
        m, result, _ = _extract(game_dir, "TAG_CARD_SET", with_binaries=False)
        assert m.is_error(result)

    def test_error_when_subprocess_fails(self, game_dir):
        m, result, _ = _extract(
            game_dir, "TAG_CARD_SET",
            run_result=MagicMock(returncode=1, stderr="parse error"))
        assert m.is_error(result)

    def test_error_when_json_parse_fails(self, game_dir):
        m, result, _ = _extract(
            game_dir, "TAG_CARD_SET",
            run_result=MagicMock(returncode=0, stdout="not json"))
        assert m.is_error(result)

    def test_error_when_game_path_fails(self):
        m = EnumExtractorModule()
        with patch.object(enum_mod.paths, "game",
                          return_value=enum_mod.paths._err("no game")):
            result = m.extract("TAG_CARD_SET")
        assert m.is_error(result)

    def test_nested_type_name_passed_as_is(self, game_dir):
        _, _, mock_run = _extract(
            game_dir, "RewardItem.UnlockableGameMode",
            run_result=MagicMock(returncode=0, stdout='{"4": "NATURE"}'))
        assert mock_run.call_args[0][0][-1] == "RewardItem.UnlockableGameMode"

    def test_namespace_qualified_name_passed_as_is(self, game_dir):
        _, _, mock_run = _extract(
            game_dir, "Assets.Card.CardTextBuilderType",
            run_result=MagicMock(returncode=0, stdout="{}"))
        assert mock_run.call_args[0][0][-1] == "Assets.Card.CardTextBuilderType"
