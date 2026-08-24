"""卡牌信息字段规则——每个信息行用 @info_field 注册。

与 stats / identity 同模式：装饰器注册 → 统一 build_* 入口收集。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from ..record import CardRecord

# ── 注册表 ──

_registry: list[Callable] = []


def info_field(fn: Callable) -> Callable:
    """注册一个卡牌信息字段。函数接收 CardRecord，返回 dict | None。"""
    _registry.append(fn)
    return fn


# ── 入口 ──


def build_card_info(card: CardRecord) -> list[dict[str, Any]]:
    fields: list[dict[str, Any]] = []
    for fn in _registry:
        result = fn(card)
        if result is not None:
            fields.append(result)
    return fields


# ── 信息字段定义 ──


@info_field
def first_seen(card: CardRecord) -> dict[str, Any] | None:
    v = card.first_seen_version
    if not v:
        return None
    return {"label": "首次出现", "value": v}


@info_field
def bg_races(card: CardRecord) -> dict[str, Any] | None:
    c = card.special["bacon_race_pool"]
    if c is None or not c["value"]:
        return None
    return {"label": c["label"], "value": c["value"]}


@info_field
def bg_banned_races(card: CardRecord) -> dict[str, Any] | None:
    c = card.special["banned_bacon_race_pool"]
    if c is None or not c["value"]:
        return None
    return {"label": c["label"], "value": c["value"]}
