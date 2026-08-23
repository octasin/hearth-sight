"""game_tag 常量表防线。

意图源: src/server/infra/game_tag.py 模块 docstring（人工编目的 well-known 值表，
值对照游戏 GAME_TAG.cs；无专属 spec，60 个成员全部被 src 消费）。防线三件：
值锚点（误改即红）、无别名（IntEnum 重复值会静默合并成 alias）、int 身份
（值直接进 SQL 参数与 int 比较）。reverse lookup 等 IntEnum 机器语义不测。
"""

from src.server.infra.game_tag import CardSet, CardType, GameTag


def test_anchor_values_basic_and_identity():
    """基础属性与身份分区锚点——值对照 GAME_TAG.cs，误改即红。"""
    assert GameTag.COST == 48
    assert GameTag.ATK == 47
    assert GameTag.HEALTH == 45
    assert GameTag.DURABILITY == 54
    assert GameTag.ARMOR == 292
    assert GameTag.CLASS == 199
    assert GameTag.CARD_TYPE == 202
    assert GameTag.RARITY == 203
    assert GameTag.RACE == 200
    assert GameTag.SPELL_SCHOOL == 1635


def test_anchor_values_bg():
    """BG 分区锚点（禁用种族/伙伴/畸变/饰品/时空扭曲/暗月/任务奖励池）。"""
    assert GameTag.TECH_LEVEL == 1440
    assert GameTag.BG_LOW_ARMOR == 2954
    assert GameTag.BG_DUOS_ARMOR == 3206
    assert GameTag.BG_DUOS_EXCLUSIVE == 3166
    assert GameTag.BG_DUOS_DISABLED == 3167
    assert GameTag.BG_TRIPLE_CARD == 1429
    assert GameTag.BG_TRIPLE_TARGET == 1471
    assert GameTag.BG_SKIN_PARENT == 2153
    assert GameTag.BG_BUDDY_POOL == 2130
    assert GameTag.BG_BANNED_RACE_1 == 2703
    assert GameTag.BG_BANNED_RACE_4 == 3133
    assert GameTag.BG_ANOMALY_WEIGHT_HIGH == 3017
    assert GameTag.BG_ANOMALY_WEIGHT_LOW == 3059
    assert GameTag.BG_TRINKET_WEIGHT == 3443
    assert GameTag.BG_TRINKET_POOL == 3551
    assert GameTag.BG_TIMEWARP_POOL == 4462
    assert GameTag.BG_DARKMOON_POOL == 1735
    assert GameTag.BG_QUEST_POOL == 2466
    assert GameTag.BG_REWARD_POOL == 2641


def test_anchor_values_manual_catalogue():
    """人工编目组锚点——docstring 声明不在 C# GAME_TAG 中的两组值。"""
    # 酒馆任务·种族系数（按 card_race sort_order 编目）
    assert GameTag.BG_QUEST_NO_BEAST == 2643
    assert GameTag.BG_QUEST_NO_UNDEAD == 2652
    # DK 符文 / 任务数量
    assert GameTag.DK_BLOOD == 2196
    assert GameTag.DK_FROST == 2197
    assert GameTag.DK_UNHOLY == 2198
    assert GameTag.QUEST_PROGRESS_TOTAL == 535


def test_card_type_anchor_values():
    """CardType 取值域锚点（当前版本实际有卡在用的值）。"""
    assert CardType.INVALID == 0
    assert CardType.HERO == 3
    assert CardType.MINION == 4
    assert CardType.SPELL == 5
    assert CardType.WEAPON == 7
    assert CardType.HERO_POWER == 10
    assert CardType.MERCENARY == 23
    assert CardType.HERO_BUDDY == 24
    assert CardType.LOCATION == 39
    assert CardType.REWARD == 40
    assert CardType.BG_SPELL == 42
    assert CardType.ANOMALY == 43
    assert CardType.TRINKET == 44


def test_card_set_battlegrounds():
    assert CardSet.BATTLEGROUNDS == 1453


def test_no_alias_members():
    """无重复值——IntEnum 同值成员会静默成为别名，编目错误应显式失败。"""
    for cls in (GameTag, CardType, CardSet):
        values = [m.value for m in cls]
        assert len(values) == len(set(values)), f"{cls.__name__} 存在重复值"


def test_int_identity():
    """IntEnum 成员即 int——下游直接进 SQL 参数与 int 算术。"""
    assert isinstance(GameTag.COST, int)
    assert GameTag.COST + 1 == 49
    assert isinstance(CardType.HERO, int)
