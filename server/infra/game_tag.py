"""游戏枚举——tag ID 和常用值。

用法:
    from src.server.infra.game_tag import GameTag, CardType, CardSet

    GameTag.COST           # → 48
    GameTag(48)            # → GameTag.COST
    int(GameTag.COST)      # → 48

    CardType.HERO          # → 3
    CardType(3)            # → CardType.HERO
"""

from __future__ import annotations

from enum import IntEnum


class GameTag(IntEnum):
    """Well-known tag ID。"""

    # ── 基础属性 ──
    COST = 48
    ATK = 47
    HEALTH = 45
    DURABILITY = 54
    ARMOR = 292

    # ── 身份 ──
    CLASS = 199
    MULTI_CLASS = 476
    CARD_TYPE = 202
    RARITY = 203
    RACE = 200
    SPELL_SCHOOL = 1635

    # ── BG ──
    TECH_LEVEL = 1440
    BG_LOW_ARMOR = 2954
    BG_DUOS_ARMOR = 3206

    # ── DK 符文 ──
    DK_BLOOD = 2196
    DK_FROST = 2197
    DK_UNHOLY = 2198


    QUEST_PROGRESS_TOTAL = 535 # 任务数量要求
    # ── BG 任务（不在 C# GAME_TAG 中）──
    BG_QUEST_POOL = 2466  # 酒馆任务池
    BG_REWARD_POOL = 2641  # 酒馆奖励池
    BG_QUEST_BASE_COEFFICIENT = 2642  # 酒馆任务·基础系数
    BG_REWARD_BASE_COEFFICIENT = 2467  # 酒馆任务·奖励基础系数
    BG_QUEST_REWARD_WEIGHT = 2653  # 酒馆任务·奖励刷出概率

    # 酒馆任务·种族系数（不在 C# GAME_TAG 中，按 card_race sort_order 排列）
    BG_QUEST_NO_UNDEAD = 2652    # 亡灵
    BG_QUEST_NO_ELEMENTAL = 2649 # 元素
    BG_QUEST_NO_MECH = 2646      # 机械
    BG_QUEST_NO_MURLOC = 2647    # 鱼人
    BG_QUEST_NO_DEMON = 2644     # 恶魔
    BG_QUEST_NO_QUILBOAR = 2650  # 野猪人
    BG_QUEST_NO_NAGA = 2651      # 纳迦
    BG_QUEST_NO_BEAST = 2643     # 野兽
    BG_QUEST_NO_DRAGON = 2645    # 龙
    BG_QUEST_NO_PIRATE = 2648    # 海盗


class CardType(IntEnum):
    """CARD_TYPE tag 的值（当前版本实际有卡在用的值）。"""

    INVALID = 0
    GAME = 1
    PLAYER = 2
    HERO = 3          # 英雄
    MINION = 4        # 随从
    SPELL = 5         # 法术
    ENCHANTMENT = 6   # 附加效果
    WEAPON = 7        # 武器
    ITEM = 8          # 物品
    TOKEN = 9         # 替代物
    HERO_POWER = 10   # 英雄技能
    BLANK = 11
    GAME_MODE_BUTTON = 12
    MOVE_MINION_HOVER_TARGET = 22
    MERCENARY = 23    # LETTUCE_ABILITY
    HERO_BUDDY = 24   # 英雄伙伴
    LOCATION = 39     # 地标
    REWARD = 40       # 奖励
    BG_SPELL = 42     # 法术（酒馆）
    ANOMALY = 43      # 畸变
    TRINKET = 44      # 饰品
    PET = 45


class CardSet(IntEnum):
    """Well-known 系列 ID。"""

    BATTLEGROUNDS = 1453
