"""Stat 属性行规则——每个 stat 用 @stat_rule 注册，BG 任务用 @bg_quest_stat_rule。

build_stats 内部自动判断：满足 BG 任务条件 → 走 quest 注册表；否则走默认注册表。
两个注册表返回格式相同。颜色用 OKLab (a, b) chroma，L 值统一由模块常量控制。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TYPE_CHECKING

from src.server.infra.game_tag import CardType, GameTag

if TYPE_CHECKING:
    from ..record import CardRecord

# ── OKLab L 常量 ──
_BG_L = 0.95
_FG_VALUE_L = 0.50
_FG_LABEL_L = 0.25

# ── 默认 Stat 注册表 ──

_registry: list[Callable] = []


def stat_rule(fn: Callable) -> Callable:
    _registry.append(fn)
    return fn


# ── BG Quest Stat 注册表 ──

_bg_quest_registry: list[Callable] = []


def bg_quest_stat_rule(fn: Callable) -> Callable:
    """注册 BG 任务奖励 stat。与 @stat_rule 互斥——满足 BG 条件时只走此注册表。"""
    _bg_quest_registry.append(fn)
    return fn


# ── 辅助 ──

def _oklab_css(l: float, a: float, b: float) -> str:
    return f"oklab({l:.3f} {a:.3f} {b:.3f})"


def _apply_colors(stat: dict[str, Any]) -> dict[str, Any]:
    """为 stat dict 注入 bg / color / label_color CSS 字符串。"""
    ab = stat.get("ab")
    if ab is None:
        return stat
    a, b = ab
    stat["bg"] = _oklab_css(_BG_L, a, b)
    stat["color"] = _oklab_css(_FG_VALUE_L, a, b)
    stat["label_color"] = _oklab_css(_FG_LABEL_L, a, b)
    return stat


# ── 入口 ──

def build_stats(card: CardRecord) -> list[dict[str, Any]]:
    if _is_bg_quest_or_reward(card):
        raw = _build_bg_quest_stats(card)
    else:
        raw = _build_default_stats(card)
    return [_apply_colors(s) for s in raw]


def _build_default_stats(card: CardRecord) -> list[dict[str, Any]]:
    stats: list[dict[str, Any]] = []
    for fn in _registry:
        result = fn(card)
        if result is not None:
            stats.append(result)
    return stats


def _build_bg_quest_stats(card: CardRecord) -> list[dict[str, Any]]:
    stats: list[dict[str, Any]] = []
    for fn in _bg_quest_registry:
        result = fn(card)
        if result is not None:
            stats.append(result)
    return stats


def _is_bg_quest_or_reward(card: CardRecord) -> bool:
    return card.exists(GameTag.BG_QUEST_POOL) or card.exists(GameTag.BG_REWARD_POOL)


# ── Stat 定义 ──


@stat_rule
def cost(card: CardRecord) -> dict | None:
    if card.is_bg_minion:
        return None
    return {"label": "费用", "value": card.get_tag(GameTag.COST), "ab": (-0.0417, -0.1241)}


@stat_rule
def atk(card: CardRecord) -> dict | None:
    if card.get_tag(GameTag.CARD_TYPE) not in (CardType.WEAPON, CardType.MINION, CardType.MERCENARY) and card.get_tag(
            GameTag.ATK) <= 0:
        return None
    return {"label": "攻击力", "value": card.get_tag(GameTag.ATK), "ab": (0.1730, 0.0871)}


@stat_rule
def health(card: CardRecord) -> dict | None:
    if card.get_tag(GameTag.CARD_TYPE) not in (CardType.HERO, CardType.MINION, CardType.WEAPON, CardType.LOCATION,
                                               CardType.MERCENARY) and card.get_tag(GameTag.HEALTH) <= 0:
        return None
    return {"label": "生命值", "value": card.get_tag(GameTag.HEALTH), "ab": (-0.1092, 0.0788)}


@stat_rule
def durability(card: CardRecord) -> dict | None:
    if card.get_tag(GameTag.CARD_TYPE) != CardType.WEAPON and card.get_tag(GameTag.DURABILITY) <= 0:
        return None
    return {"label": "耐久度", "value": card.get_tag(GameTag.DURABILITY), "ab": (0.0653, 0.1251)}


@stat_rule
def armor(card: CardRecord) -> dict | None:
    if card.get_tag(GameTag.CARD_TYPE) != CardType.HERO and card.get_tag(GameTag.ARMOR) <= 0:
        return None
    return {"label": "护甲", "value": card.get_tag(GameTag.ARMOR), "ab": (-0.0260, -0.0299)}


@stat_rule
def blood_rune(card: CardRecord) -> dict | None:
    v = card.get_tag(GameTag.DK_BLOOD)
    if v > 0:
        return {"label": "鲜血符文", "value": v, "ab": (0.1730, 0.0871)}
    return None


@stat_rule
def frost_rune(card: CardRecord) -> dict | None:
    v = card.get_tag(GameTag.DK_FROST)
    if v > 0:
        return {"label": "冰霜符文", "value": v, "ab": (-0.0417, -0.1241)}
    return None


@stat_rule
def unholy_rune(card: CardRecord) -> dict | None:
    v = card.get_tag(GameTag.DK_UNHOLY)
    if v > 0:
        return {"label": "邪恶符文", "value": v, "ab": (-0.1092, 0.0788)}
    return None


@stat_rule
def tech_level(card: CardRecord) -> dict | None:
    v = card.get_tag(GameTag.TECH_LEVEL)
    if v > 0:
        return {"label": "酒馆等级", "value": v, "ab": (0.0146, 0.1455)}
    return None


@stat_rule
def bg_low_armor(card: CardRecord) -> dict | None:
    v = card.get_tag(GameTag.BG_LOW_ARMOR)
    if v > 0:
        return {"label": "护甲", "sublabel": "bg<6k分", "value": v, "ab": (-0.0260, -0.0299)}
    return None


@stat_rule
def bg_duos_armor(card: CardRecord) -> dict | None:
    v = card.get_tag(GameTag.BG_DUOS_ARMOR)
    if v > 0:
        return {"label": "护甲", "sublabel": "bg duos", "value": v, "ab": (-0.0260, -0.0299)}
    return None


# ── Bg Quest Stat 定义 ──


# 基础 quest 参数色
_Q_AB = {
    "基础要求": (0.0075, 0.1313),
    "基础系数": (-0.0342, -0.0921),
    "奖励刷出权重": (-0.1055, 0.0650),
}

# ban 种族系数色 = 对应职业色
_TRIBE_AB = {
    "亡灵":   (-0.0603, -0.0485),  # → 死亡骑士
    "元素":   (0.0009, -0.0749),   # → 法师
    "机械":   (0.0415, 0.1109),    # → 圣骑士
    "鱼人":   (0.0066, -0.0766),   # → 萨满祭司
    "恶魔":   (0.0538, -0.0471),   # → 术士
    "野猪人": (0.0313, 0.0601),    # → 德鲁伊
    "纳迦":   (-0.0979, 0.1385),   # → 恶魔猎手
    "野兽":   (-0.0603, 0.0663),   # → 猎人
    "龙":     (0.0985, 0.0586),    # → 战士
    "海盗":   (0.0015, -0.0105),   # → 潜行者
}


@bg_quest_stat_rule
def quest_reward_weight(card: CardRecord) -> dict | None:
    v = card.get_tag(GameTag.BG_QUEST_REWARD_WEIGHT)
    if v == 0:
        return None
    return {"label": "刷出权重", "value": v, "ab": _Q_AB["奖励刷出权重"]}


@bg_quest_stat_rule
def quest_requirement(card: CardRecord) -> dict | None:
    if not card.exists(GameTag.BG_QUEST_POOL):
        return None
    return {"label": "基础要求", "value": card.get_tag(GameTag.QUEST_PROGRESS_TOTAL), "ab": _Q_AB["基础要求"]}


@bg_quest_stat_rule
def quest_base_coefficient(card: CardRecord) -> dict | None:
    if card.exists(GameTag.BG_QUEST_POOL):
        v = card.get_tag(GameTag.BG_QUEST_BASE_COEFFICIENT)
    elif card.exists(GameTag.BG_REWARD_POOL):
        v = card.get_tag(GameTag.BG_REWARD_BASE_COEFFICIENT)
    else:
        return None
    return {"label": "基础系数", "value": v, "ab": _Q_AB["基础系数"]}


def _tribe_stat(label: str, tag_id: int, card: CardRecord) -> dict | None:
    v = card.get_tag(tag_id)
    if v == 0:
        return None
    return {"label": f"ban{label}系数", "value": v, "ab": _TRIBE_AB[label]}


_TRIBE_TAGS = [
    ("亡灵", GameTag.BG_QUEST_NO_UNDEAD),
    ("元素", GameTag.BG_QUEST_NO_ELEMENTAL),
    ("机械", GameTag.BG_QUEST_NO_MECH),
    ("鱼人", GameTag.BG_QUEST_NO_MURLOC),
    ("恶魔", GameTag.BG_QUEST_NO_DEMON),
    ("野猪人", GameTag.BG_QUEST_NO_QUILBOAR),
    ("纳迦", GameTag.BG_QUEST_NO_NAGA),
    ("野兽", GameTag.BG_QUEST_NO_BEAST),
    ("龙", GameTag.BG_QUEST_NO_DRAGON),
    ("海盗", GameTag.BG_QUEST_NO_PIRATE),
]

for _tribe_name, _tribe_tag in _TRIBE_TAGS:
    @bg_quest_stat_rule
    def _tribe_stat_rule(card: CardRecord, _name=_tribe_name, _tag=_tribe_tag) -> dict | None:
        return _tribe_stat(_name, _tag, card)
