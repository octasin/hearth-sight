"""全仓测试共用 fixture。"""

from pathlib import Path

import pytest

import src.card_image.render as _render


@pytest.fixture(autouse=True)
def _isolate_player_log(tmp_path):
    """测试绝不触碰本机真实 Player.log（W3 ⑦）。

    _preserve_player_log 会把渲染异常时的 Player.log 拷进 logs/card_image/ 取证目录；
    不隔离时测试在本机装过炉石的情况下会污染真实取证树（存量 v_unknown/ 20M 实录）。
    钉到 tmp 下的不存在路径后 exists() 恒 False，取证目录零写入。
    """
    orig = (_render.PLAYER_LOG, _render.PLAYER_PREV_LOG)
    _render.PLAYER_LOG = tmp_path / "Player.log"
    _render.PLAYER_PREV_LOG = tmp_path / "Player-prev.log"
    yield
    _render.PLAYER_LOG, _render.PLAYER_PREV_LOG = orig
