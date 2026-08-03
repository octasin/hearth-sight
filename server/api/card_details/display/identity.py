"""Identity chip 规则——每个 chip 用 @identity_rule 注册。

颜色由前端 CSS class 控制，后端只传分类名和 CSS class 名。
色值定义在 src/web/shared/identity_chips.css，改色无需动后端。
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


# ── CSS class 映射 ──

_CATEGORY_PREFIX: dict[str, str] = {
    "职业": "class",
    "类型": "type",
    "稀有度": "rarity",
    "种族": "race",
    "法术派系": "school",
    "系列": "set",
}


def _chip_class(category: str, label: str) -> str:
    """将 category + label 映射到 identity_chips.css 中的 class 名。"""
    if category == "系列":
        return "ic-set"
    prefix = _CATEGORY_PREFIX.get(category, "")
    return f"ic-{prefix}-{label}"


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
        c["css_class"] = _chip_class(c["category"], c["label"])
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
