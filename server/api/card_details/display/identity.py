"""Identity chip 规则——每个 chip 用 @identity_rule 注册。

颜色用 CSS oklab() 格式：bg L=0.95，color L=0.34。
色表存 (L, a, b)，调色在 lab/sandbox/style_guide/class_colors.html，
定稿后用脚本转成 OKLab 更新下表。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TYPE_CHECKING

from src.server.infra.game_tag import GameTag
from src.server.infra.tag_registry import tag_registry

if TYPE_CHECKING:
    from ..record import CardRecord


def _resolve(tag_id: int, value: int) -> str | list | None:
    from src.server.infra.tag_enum import tag_enum
    meta = tag_registry.data.get("tags", {}).get(str(tag_id), {})
    tag_type = meta.get("type", "")
    variant = meta.get("enum_ref") or meta.get("bit_enum", "")
    if not variant:
        return None
    if tag_type == "bitfield":
        return tag_enum.parse_bitfield(variant, value)
    return tag_enum.get_label(variant, value)


# ── 注册表 ──

_registry: list[Callable] = []


def identity_rule(fn: Callable) -> Callable:
    _registry.append(fn)
    return fn


# ── OKLab 颜色表：(a, b)，bg L=0.95，color L=0.34 ──
# 2026-07-30: 从 Card_Inhand_Minion_*.png 卡框纹理自动提取

_CLASS_COLORS: dict[str, tuple[float, float]] = {
    "死亡骑士": (-0.0603, -0.0485),
    "德鲁伊":   (0.0313, 0.0601),
    "猎人":     (-0.0603, 0.0663),
    "法师":     (0.0009, -0.0749),
    "圣骑士":   (0.0415, 0.1109),
    "牧师":     (-0.0070, -0.0127),
    "潜行者":   (0.0015, -0.0105),
    "萨满祭司": (0.0066, -0.0766),
    "术士":     (0.0538, -0.0471),
    "战士":     (0.0985, 0.0586),
    "恶魔猎手": (-0.0979, 0.1385),
    "中立":     (0.0159, 0.0420),
}

_TYPE_COLORS: dict[str, tuple[float, float]] = {
    "英雄":   (0.0075, 0.1313),
    "随从":   (-0.0285, 0.0333),
    "法术":   (-0.0342, -0.0921),
    "武器":   (0.0629, 0.1038),
    "地标":   (0.0177, 0.0742),
    "英雄技能": (0.0069, 0.1125),
}

_RARITY_COLORS: dict[str, tuple[float, float]] = {
    "免费": (0.0000, 0.0000),
    "普通": (0.0000, 0.0000),
    "稀有": (-0.0437, -0.0996),
    "史诗": (0.1448, -0.1317),
    "传说": (0.0327, 0.1233),
}

# 种族色 = 对应职业色
_RACE_COLORS: dict[str, tuple[float, float]] = {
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

_SCHOOL_COLORS: dict[str, tuple[float, float]] = {
    "奥术": (0.0875, -0.0577),
    "火焰": (0.1142, 0.0874),
    "冰霜": (-0.0764, -0.0452),
    "自然": (-0.1410, 0.1042),
    "神圣": (-0.0237, 0.0729),
    "暗影": (0.0638, -0.1697),
    "邪能": (-0.1468, 0.1183),
}

# 系列无 per-label 色，用 rgba 兜底
_SERIES_FALLBACK = "rgba(200,170,100,.35)"

_LABEL_MAP: dict[str, dict[str, tuple[float, float]]] = {
    "职业": _CLASS_COLORS,
    "类型": _TYPE_COLORS,
    "稀有度": _RARITY_COLORS,
    "种族": _RACE_COLORS,
    "法术派系": _SCHOOL_COLORS,
}


def _oklab_css(l: float, a: float, b: float) -> str:
    return f"oklab({l:.3f} {a:.3f} {b:.3f})"


def _get_chip_colors(category: str, label: str) -> dict[str, str]:
    """返回 chip 的 bg/color CSS oklab() 字符串。系列 fallback 到 rgba。"""
    if category == "系列":
        return {"bg": _SERIES_FALLBACK}
    label_map = _LABEL_MAP.get(category, {})
    ab = label_map.get(label)
    if ab is None:
        return {}
    a, b = ab
    return {
        "bg": _oklab_css(0.95, a, b),
        "color": _oklab_css(0.34, a, b),
    }


# ── 入口 ──

def build_identity(card: CardRecord) -> list[dict[str, Any]]:
    chips: list[dict[str, Any]] = []
    for fn in _registry:
        result = fn(card)
        if result is None:
            continue
        if isinstance(result, list):
            chips.extend(result)
        else:
            chips.append(result)
    for c in chips:
        c.update(_get_chip_colors(c["category"], c["label"]))
    return chips


# ── Identity chip 定义 ──


@identity_rule
def player_class(card: CardRecord) -> list[dict] | None:
    v = card.special["classes"]
    if v is None or not v["value"]:
        return None
    return [{"category": "职业", "label": label} for label in v["value"]]


@identity_rule
def card_set_chip(card: CardRecord) -> dict | None:
    si = card.set_info
    if si is None:
        return None
    name = si.get("name", {})
    label = name.get("zhCN", "") if isinstance(name, dict) else ""
    if not label:
        return None
    return {"category": "系列", "label": label}


@identity_rule
def card_type_chip(card: CardRecord) -> dict | None:
    if not card.has_tag(GameTag.CARD_TYPE):
        return None
    label = _resolve(GameTag.CARD_TYPE, card.get_tag(GameTag.CARD_TYPE))
    if label:
        return {"category": "类型", "label": label}
    return None


@identity_rule
def rarity_chip(card: CardRecord) -> dict | None:
    if card.get_tag(GameTag.RARITY) <= 0:
        return None
    label = _resolve(GameTag.RARITY, card.get_tag(GameTag.RARITY))
    if label:
        return {"category": "稀有度", "label": label}
    return None


@identity_rule
def race_chip(card: CardRecord) -> list[dict] | None:
    v = card.special["race"]
    if v is None or not v["value"]:
        return None
    return [{"category": "种族", "label": label} for label in v["value"]]


@identity_rule
def spell_school_chip(card: CardRecord) -> dict | None:
    if card.get_tag(GameTag.SPELL_SCHOOL) <= 0:
        return None
    label = _resolve(GameTag.SPELL_SCHOOL, card.get_tag(GameTag.SPELL_SCHOOL))
    if label:
        return {"category": "法术派系", "label": label}
    return None
