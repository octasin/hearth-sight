"""table_views — 卡片列表表格视图的行数据构建器。

Server 启动时调用 load_caches() 初始化共享缓存。
search.py 表格模式 / compare 表格格式调用 build(view_name, cur, dbf_ids, vid)。

未实现的 view 返回 None——调用方显式处理（table_search 报错，compare 视为空）。
card_view_* PG 函数已删除（2026-08-25）：15/15 视图 Python 覆盖后 fallback
永不触发，属死代码（判例同 tests 战役），git 考古可复原。
"""

from typing import Any

from . import common as _c

# ── Registry: table_view_name → builder ──

from . import all_cards
from . import bg_minions
from . import bg_spells
from . import bg_heroes
from . import bg_quests
from . import bg_rewards
from . import bg_trinkets
from . import bg_timewarp
from . import bg_buddies
from . import bg_darkmoon
from . import bg_anomaly
from . import bg_dark_gift
from . import hero_skin
from . import bg_skin
from . import bg_bob

_BUILDERS: dict[str, Any] = {
    "card_view_all_cards": all_cards.build,
    "card_view_bg_minions": bg_minions.build,
    "card_view_bg_spells": bg_spells.build,
    "card_view_bg_heroes": bg_heroes.build,
    "card_view_bg_quests": bg_quests.build,
    "card_view_bg_rewards": bg_rewards.build,
    "card_view_bg_trinkets": bg_trinkets.build,
    "card_view_bg_timewarp": bg_timewarp.build,
    "card_view_bg_buddies": bg_buddies.build,
    "card_view_bg_darkmoon": bg_darkmoon.build,
    "card_view_bg_anomaly": bg_anomaly.build,
    "card_view_bg_dark_gift": bg_dark_gift.build,
    "card_view_hero_skin": hero_skin.build,
    "card_view_bg_skin": bg_skin.build,
    "card_view_bg_bob": bg_bob.build,
}


def load_caches(cur) -> None:
    """初始化 tag_enum + card_race 缓存（server startup 时调用）。"""
    _c.load_caches(cur)


def build(view_name: str, cur, dbf_ids: list[int], vid: int) -> list[dict] | None:
    """调用 Python builder 获取行数据。未实现的 view 返回 None。"""
    builder = _BUILDERS.get(view_name)
    if builder is None:
        return None
    return builder(cur, dbf_ids, vid)
