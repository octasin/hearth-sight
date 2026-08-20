"""search 测试共用 fixture。"""

import pytest

from src.server.infra.tag_registry import tag_registry


@pytest.fixture
def hop_names():
    """钉死 hop 跳转测试用的 tag 名 → tag_id 映射。

    registry 的 name 是三写者活数据（管线再生成 + Web 编辑 + 人工标注均可改，
    现名为 指向英雄技能 / 指向升级后英雄技能）；parser 单测只测跳转机制，
    不得随活数据漂移——测试期望名从未存在于任何一版 registry，即本 fixture 的由来。
    """
    idx = tag_registry._index
    pinned = {"英雄技能牌": 380, "升级技能牌": 1086}
    for k, v in pinned.items():
        idx[k] = v
    yield
    for k in pinned:
        idx.pop(k, None)

