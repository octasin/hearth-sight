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

    # ── BG 通用 ──
    BG_DUOS_EXCLUSIVE = 3166
    BG_DUOS_DISABLED = 3167
    BG_TRIPLE_CARD = 1429
    BG_TRIPLE_TARGET = 1471

    # ── BG 英雄 / 皮肤 ──
    HERO_POWER = 380
    BG_HERO_COST = 1078
    BG_SKIN_PARENT = 2153
    BG_SKIN_HERO = 2039
    HERO_SKIN_ID = 3564

    # ── BG 伙伴 ──
    BG_BUDDY_POOL = 2130

    # ── BG 畸变 ──
    BG_ANOMALY_WEIGHT_HIGH = 3017
    BG_ANOMALY_WEIGHT_LOW = 3059

    # ── BG 饰品 ──
    BG_TRINKET_WEIGHT = 3443
    BG_LESSER_TRINKET_POOL = 3519
    BG_GREATER_TRINKET_POOL = 3524
    BG_TRINKET_POOL = 3551

    # ── BG 时空扭曲 ──
    BG_TIMEWARP_POOL = 4462
    BG_TIMEWARP_SMALL = 4466
    BG_TIMEWARP_LARGE = 4467
    BG_TIMEWARP_WEIGHT = 4479

    # ── BG 禁用种族（复合 tag，不在 C# GAME_TAG 中）──
    BG_BANNED_RACE_1 = 2703
    BG_BANNED_RACE_2 = 3131
    BG_BANNED_RACE_3 = 3132
    BG_BANNED_RACE_4 = 3133

    # ── BG 暗月 ──
    BG_DARKMOON_POOL = 1735

    # ── BG 任务 / 奖励 ──
    BG_QUEST_POOL = 2466
    BG_REWARD_POOL = 2641
    BG_QUEST_BASE_COEFFICIENT = 2642
    BG_REWARD_BASE_COEFFICIENT = 2467
    BG_QUEST_REWARD_WEIGHT = 2653
    BG_QUEST_TRIBE_COEFFICIENT = 2674
    BG_REWARD_COEFFICIENT = 2795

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
