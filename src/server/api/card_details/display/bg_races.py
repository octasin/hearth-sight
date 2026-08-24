"""BG 种族展示——种族绑定 + 禁用种族，位于 identity 和 keyword 之间。

两个 array 中至少一个非空时才渲染。
颜色由前端 identity_chips.css 控制。
"""

from __future__ import annotations

from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from ..record import CardRecord


def _build_entries(card: CardRecord, special_key: str) -> list[dict[str, Any]]:
    c = card.special[special_key]
    if c is None or not c["value"]:
        return []
    entries: list[dict[str, Any]] = []
    for label in c["value"]:
        entries.append({
            "label": label,
            "css_class": f"ic-race-{label}",
        })
    return entries


def build_bg_races(card: CardRecord) -> dict[str, Any]:
    bound = _build_entries(card, "bacon_race_pool")
    banned = _build_entries(card, "banned_bacon_race_pool")
    return {"bound": bound, "banned": banned}
