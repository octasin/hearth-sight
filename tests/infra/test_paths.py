"""paths 路径解析——仓根锚定与游戏目录候选链。

意图源: docs/specs/infra/paths/spec.md（game() 遍历策略列表返回第一个通过
Hearthstone.exe 校验的候选，全失败返回哨兵；root() 向上三级推导不会失败）。
legacy 两条空洞弃（isinstance Path / 重复调用相等是 Python 常识）；
真实环境 smoke（未装游戏则 skip）保留。候选链经注入走真实现。
"""

from pathlib import Path
from unittest.mock import patch

import pytest

from src.infra.paths import PathsModule, paths


def test_root_is_repo_root():
    """root() = 模块位置向上三级 = 仓根（pyproject.toml 为锚定物）。"""
    root = paths.root()
    assert (root / "pyproject.toml").exists()
    assert (root / "src" / "infra").is_dir()


def _make_with_candidates(candidates):
    m = PathsModule()
    return m, patch.object(m, "_iter_candidates", return_value=iter(candidates))


class TestGame:
    def test_returns_first_verified_candidate(self, tmp_path):
        """spec：返回第一个通过 Hearthstone.exe 校验的候选。"""
        bad = tmp_path / "no_exe"
        bad.mkdir()
        good = tmp_path / "with_exe"
        good.mkdir()
        (good / "Hearthstone.exe").write_text("x")
        m, env = _make_with_candidates([bad, good])
        with env:
            assert m.game() == good

    def test_all_candidates_fail_returns_sentinel(self, tmp_path):
        """候选存在但都无 Hearthstone.exe → 哨兵错误。"""
        d1 = tmp_path / "a"; d1.mkdir()
        d2 = tmp_path / "b"; d2.mkdir()
        m, env = _make_with_candidates([d1, d2])
        with env:
            result = m.game()
        assert m.is_error(result)
        assert "failed to locate" in m.error_message(result)

    def test_no_candidates_returns_sentinel(self):
        m, env = _make_with_candidates([])
        with env:
            result = m.game()
        assert m.is_error(result)

    def test_game_cached_per_instance(self, tmp_path):
        """lru_cache：同一实例二次调用不重迭代候选。"""
        good = tmp_path / "with_exe"
        good.mkdir()
        (good / "Hearthstone.exe").write_text("x")
        m = PathsModule()
        calls = []

        def candidates():
            calls.append(1)
            return iter([good])

        with patch.object(m, "_iter_candidates", side_effect=candidates):
            assert m.game() == good
            assert m.game() == good
        assert len(calls) == 1


def test_real_environment_smoke():
    """真实链 smoke：product_db 解析 → Hearthstone.exe 校验（未装游戏则 skip）。"""
    result = paths.game()
    if paths.is_error(result):
        pytest.skip(f"Game not installed: {paths.error_message(result)}")
    assert isinstance(result, Path)
    assert (result / "Hearthstone.exe").exists()
