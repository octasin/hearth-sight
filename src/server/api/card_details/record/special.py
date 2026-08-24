"""
Special field resolver — 按 special_fields.toml 声明的字段单独解析。

SpecialFields 是卡牌级别的访问器，内部缓存已解析的字段。
每个 special 字段通过 @special_field 装饰器注册解析函数。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TYPE_CHECKING

from src.server.infra.game_tag import GameTag
from src.server.infra.keyword_text import keyword_text
from src.server.infra.special_field_registry import special_field_registry
from src.server.infra.tag_enum import tag_enum

if TYPE_CHECKING:
    from .card import CardRecord


# ── 注册表 ──

_registry: dict[str, Callable] = {}


def special_field(key: str):
    """注册一个 special 字段的解析函数。key 对应 special_fields.toml 中的 fields 键。"""
    def decorator(fn: Callable) -> Callable:
        _registry[key] = fn
        return fn
    return decorator


# ── SpecialFields 访问器 ──

class SpecialFields:
    """单卡特殊字段访问器，支持 dict-like 访问 + 内部缓存。"""

    def __init__(self, card: CardRecord) -> None:
        self._card = card
        self._cache: dict[str, dict[str, Any] | None] = {}

    def __getitem__(self, key: str) -> dict[str, Any] | None:
        if key not in self._cache:
            self._cache[key] = _resolve(self._card, key)
        return self._cache[key]

    def get(self, key: str) -> dict[str, Any] | None:
        return self[key]


# ── 分发 ──

def _resolve(card: CardRecord, key: str) -> dict[str, Any] | None:
    field_meta = special_field_registry.data.get("fields", {}).get(key)
    if field_meta is None:
        return None

    handler = _registry.get(key)
    if handler is None:
        return None

    result = handler(card)
    return {
        "label": field_meta["label"],
        "type": field_meta["type"],
        "value": result,
    }


# ── 字段解析 ──


@special_field("classes")
def _resolve_classes(card: CardRecord) -> list[str]:
    """职业 — 多职业走 bitmask(476)，单职业走 tag 199。"""
    if card.get_tag(GameTag.MULTI_CLASS) > 0:
        label = tag_enum.parse_bitfield("s_classNames", card.get_tag(GameTag.MULTI_CLASS))
        if isinstance(label, list):
            return [item.get("label", "") for item in label]
    if card.has_tag(GameTag.CLASS):
        label = tag_enum.get_label("s_classNames", card.get_tag(GameTag.CLASS))
        if label:
            return [label]
    return []


@special_field("race")
def _resolve_race(card: CardRecord) -> list[str]:
    """种族 — 主种族 tag 200 + 辅助种族 tag 2522~2588。"""
    from src.server.infra.card_race import card_race

    hit: set[int] = set()
    race_val = card.get_tag(GameTag.RACE)
    if race_val > 0:
        hit.add(race_val)
    for _, tag_id, _ in card_race.entries():
        if card.get_tag(tag_id) > 0:
            race_id = card_race.tag_to_race(tag_id)
            if race_id is not None:
                hit.add(race_id)

    if not hit:
        return []

    order: dict[int, int] = {}
    for race_id, _, sort_order in card_race.entries():
        if race_id not in order:
            order[race_id] = sort_order if sort_order >= 0 else 999

    race_labels = tag_enum.labels("s_raceNames")
    sorted_hits = sorted(hit, key=lambda rid: order.get(rid, 999))
    return [race_labels.get(rid, {}).get("zhCN", "") for rid in sorted_hits]


@special_field("keywords")
def _resolve_keywords(card: CardRecord) -> list[str]:
    """关键字 — 卡牌自身拥有的关键字机制（非引用或 is_power_keyword）。"""
    result: list[str] = []
    for tid in keyword_text.ids():
        if card.has_tag(tid):
            name = keyword_text.get_name(tid)
            if name:
                result.append(name)
    return result


@special_field("ref_keywords")
def _resolve_ref_keywords(card: CardRecord) -> list[str]:
    """引用关键字 — 卡牌文本中引用但不一定自身拥有的关键字。"""
    result: list[str] = []
    for tid in keyword_text.ids():
        if card.has_ref_tag(tid):
            name = keyword_text.get_name(tid)
            if name:
                result.append(name)
    return result


@special_field("set")
def _resolve_set(card: CardRecord) -> list[str]:
    """扩展包 — 从 set_info 取扩展包名。"""
    si = card.set_info
    if si is None:
        return []
    name = si.get("name", {})
    label = name.get("zhCN", "") if isinstance(name, dict) else ""
    if label:
        return [label]
    return []


@special_field("standard")
def _resolve_standard(card: CardRecord) -> bool:
    """标准模式 — 卡牌所属扩展包是否在标准环境。"""
    si = card.set_info
    if si is None:
        return False
    return bool(si.get("is_standard"))


@special_field("wild")
def _resolve_wild(card: CardRecord) -> bool:
    """狂野模式 — 卡牌所属扩展包是否在狂野环境。"""
    si = card.set_info
    if si is None:
        return False
    return bool(si.get("is_wild"))


@special_field("bacon_race_pool")
def _resolve_bacon_race_pool(card: CardRecord) -> list[str]:
    """酒馆·种族绑定 — BACON_SUBSET_* tag 经 bacon_subset_race 归一为种族，
    按 card_race.sort_order 游戏序（客户端 GetRacesForTrinket 同路径）。
    无绑定 → 中立。标签用 s_raceNamesBattlegrounds（26=融合怪，非 s_raceNames 的"全部"）。"""
    from src.server.infra.bacon_subset_race import bacon_subset_race

    hits: list[tuple[int, int]] = []  # [(sort_order, race_id)]
    for tid, race_id, sort_order in bacon_subset_race.entries():
        if card.get_tag(tid) > 0:
            hits.append((sort_order, race_id))
    if not hits:
        return ["中立"]
    hits.sort()
    labels = tag_enum.labels("s_raceNamesBattlegrounds")
    return [labels.get(rid, {}).get("zhCN", "") for _, rid in hits]


@special_field("banned_bacon_race_pool")
def _resolve_banned_bacon_race_pool(card: CardRecord) -> list[str]:
    """酒馆·禁用种族 — 4 槽位 tag 值即 race_id，按游戏序。"""
    from src.server.infra.bacon_subset_race import bacon_subset_race  # noqa: F401 — 排序源同表族
    from src.server.infra.card_race import card_race

    order: dict[int, int] = {}
    for race_id, _, sort_order in card_race.entries():
        order.setdefault(race_id, sort_order if sort_order >= 0 else 999)

    hits: list[tuple[int, int]] = []
    for tid in (2703, 3131, 3132, 3133):
        v = card.get_tag(tid)
        if v > 0:
            hits.append((order.get(v, 999), v))
    if not hits:
        return []
    hits.sort()
    labels = tag_enum.labels("s_raceNamesBattlegrounds")
    return [labels.get(rid, {}).get("zhCN", "") for _, rid in hits]
