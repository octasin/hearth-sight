"""Composite field resolver — 按 composites.toml 定义解析复合字段值。

Composites 是卡牌级别的访问器，内部缓存已解析的字段。
每种 field_type 通过 @resolver 装饰器注册对应的解析函数。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TYPE_CHECKING

from src.server.infra.composite_registry import composite_registry
from src.server.infra.tag_enum import tag_enum

if TYPE_CHECKING:
    from .card import CardRecord


# ── 注册表 ──

_resolvers: dict[str, Callable] = {}


def resolver(type_name: str):
    """注册复合字段类型的解析函数。"""
    def decorator(fn: Callable) -> Callable:
        _resolvers[type_name] = fn
        return fn
    return decorator


# ── Composites 访问器 ──

class Composites:
    """单卡复合字段访问器，支持 dict-like 访问 + 内部缓存。"""

    def __init__(self, card: CardRecord) -> None:
        self._card = card
        self._cache: dict[str, dict[str, Any] | None] = {}

    def __getitem__(self, label: str) -> dict[str, Any] | None:
        if label not in self._cache:
            self._cache[label] = _resolve(self._card, label)
        return self._cache[label]

    def get(self, label: str) -> dict[str, Any] | None:
        return self[label]


# ── 分发 ──

def _resolve(card: CardRecord, label: str) -> dict[str, Any] | None:
    fields: list[dict] = composite_registry.data.get("fields", [])
    field = next((f for f in fields if f.get("label") == label), None)
    if field is None:
        return None

    field_type = field.get("type", "")
    handler = _resolvers.get(field_type)
    if handler is None:
        return None

    return {
        "label": label,
        "type": field_type,
        "value": handler(card, field),
    }


# ── 类型解析 ──

@resolver("enum_set")
def _resolve_enum_set(card: CardRecord, field: dict) -> list[str]:
    enum_ref = field.get("enum_ref", "")
    result: list[str] = []
    for entry in field.get("sources", []):
        tid = entry["id"]
        v = card.get_tag(tid)
        if v <= 0:
            continue
        label = tag_enum.get_label(enum_ref, v)
        if label:
            result.append(label)
    return result


@resolver("label_set")
def _resolve_label_set(card: CardRecord, field: dict) -> list[str]:
    result: list[str] = []
    for entry in field.get("sources", []):
        tid = entry["id"]
        v = card.get_tag(tid)
        if v <= 0:
            continue
        name = entry.get("name", "")
        if name:
            result.append(name)
    if not result:
        fb = field.get("fallback")
        if fb:
            return [fb]
    return result
