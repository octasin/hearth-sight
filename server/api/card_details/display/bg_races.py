"""BG 种族展示——种族绑定 + 禁用种族，位于 identity 和 keyword 之间。

两个 array 中至少一个非空时才渲染。
"""

from __future__ import annotations

from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from ..record import CardRecord

# 种族色表，与 identity.py 的 _RACE_COLORS 一致
_RACE_COLORS: dict[str, tuple[float, float]] = {
    "亡灵": (-0.0603, -0.0485),  # → 死亡骑士
    "元素": (0.0009, -0.0749),   # → 法师
    "机械": (0.0415, 0.1109),    # → 圣骑士
    "鱼人": (0.0066, -0.0766),   # → 萨满祭司
    "恶魔": (0.0538, -0.0471),   # → 术士
    "野猪人": (0.0313, 0.0601),  # → 德鲁伊
    "纳迦": (-0.0979, 0.1385),   # → 恶魔猎手
    "野兽": (-0.0603, 0.0663),   # → 猎人
    "龙": (0.0985, 0.0586),      # → 战士
    "海盗": (0.0015, -0.0105),   # → 潜行者
    "图腾": (0.0000, 0.0000),
    "融合怪": (0.0000, 0.0000),
}


def _oklab_css(l: float, a: float, b: float) -> str:
    return f"oklab({l:.3f} {a:.3f} {b:.3f})"


def _chip_colors(label: str) -> dict[str, str]:
    ab = _RACE_COLORS.get(label)
    if ab is None:
        return {}
    a, b = ab
    return {
        "bg": _oklab_css(0.95, a, b),
        "color": _oklab_css(0.34, a, b),
    }


def _build_entries(card: CardRecord, composite_key: str) -> list[dict[str, Any]]:
    c = card.composite[composite_key]
    if c is None or not c["value"]:
        return []
    entries: list[dict[str, Any]] = []
    for label in c["value"]:
        entry: dict[str, Any] = {"label": label}
        entry.update(_chip_colors(label))
        entries.append(entry)
    return entries


def build_bg_races(card: CardRecord) -> dict[str, Any]:
    bound = _build_entries(card, "酒馆·种族绑定")
    banned = _build_entries(card, "酒馆·禁用种族")
    return {"bound": bound, "banned": banned}
