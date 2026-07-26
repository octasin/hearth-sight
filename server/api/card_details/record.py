"""CardRecord — 单卡全部数据的一次性快照。

CardRecord(dbf_id, version_id) 后，首次访问任意属性时自动从 PG 加载并缓存。
"""

from __future__ import annotations

from functools import cached_property

from src.server.infra.composite_registry import composite_registry
from src.infra.pg import connect
from src.server.infra.tag_registry import tag_registry

# ── 卡牌类型枚举（tag 202 CARDTYPE）──
HERO = 3
MINION = 4
SPELL = 5
WEAPON = 7
MERCENARY = 23
LOCATION = 39

# ── Tag ID ──
CLASS = 199
RACE = 200
CARDTYPE = 202
RARITY = 203
MULTI_CLASS = 476
SPELL_SCHOOL = 1635
TECH_LEVEL = 1440

# ── Battlegrounds ──
BG_SET_ID = 1453

# ── 第二种族 boolean tag 范围 ──
_SECONDARY_RACE_FIRST = 2522
_SECONDARY_RACE_LAST = 2588
_SECONDARY_RACE_PREFIX = "第二种族·"


class _LabelResolver:
    """按 tag_id 按需解析 value_label，内部分 variant 缓存 DB 查询。"""

    def __init__(self, raw_tags: dict[int, int]) -> None:
        self._raw = raw_tags
        self._tag_meta = tag_registry.data.get("tags", {})
        self._tag_cache: dict[int, str | list | None] = {}
        self._variant_cache: dict[str, dict[int, str]] = {}

    def get(self, tag_id: int) -> str | list | None:
        if tag_id in self._tag_cache:
            return self._tag_cache[tag_id]

        meta = self._tag_meta.get(str(tag_id), {})
        variant = meta.get("enum_ref") or meta.get("bit_enum")
        tag_type = meta.get("type", "")
        val = self._raw.get(tag_id, 0)

        if not variant:
            self._tag_cache[tag_id] = None
            return None

        labels = self._variant_cache.get(variant)
        if labels is None:
            labels = self._load_variant(variant)
            self._variant_cache[variant] = labels

        if tag_type == "bitfield":
            bits = _parse_bitfield(val, labels)
            result = bits if bits else None
        else:
            result = labels.get(val)

        self._tag_cache[tag_id] = result
        return result

    def _load_variant(self, variant: str) -> dict[int, str]:
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute(
                """SELECT value, (label)."zhCN"
                   FROM tag_enum WHERE variant = %s""",
                (variant,),
            )
            return {r[0]: r[1] for r in cur.fetchall()}
        finally:
            conn.close()


class _CompositeResolver:
    """按需解析 composites.toml 定义的复合字段。

    每个字段 label 作为 key，首次访问时计算并缓存。
    """

    def __init__(self, raw_tags: dict[int, int]) -> None:
        self._raw = raw_tags
        self._cache: dict[str, list[str]] = {}
        definitions = composite_registry.data.get("fields", [])
        self._defs: dict[str, dict] = {d["label"]: d for d in definitions}
        self._variant_cache: dict[str, dict[int, str]] = {}

    def get(self, label: str) -> list[str] | None:
        if label in self._cache:
            return self._cache[label]

        field = self._defs.get(label)
        if field is None:
            return None

        ftype = field.get("type", "")
        if ftype == "enum_set":
            result = self._resolve_enum_set(field)
        elif ftype == "label_set":
            result = self._resolve_label_set(field)
        else:
            return None

        self._cache[label] = result
        return result

    def _resolve_enum_set(self, field: dict) -> list[str]:
        """enum 值并集 → label 列表。"""
        variant = field.get("enum_ref", "")
        labels = self._variant_cache.get(variant)
        if labels is None:
            labels = _load_variant(variant)
            self._variant_cache[variant] = labels
        seen: set[str] = set()
        result: list[str] = []
        for src in field.get("sources", []):
            v = self._raw.get(src["id"], 0)
            if v <= 0:
                continue
            label = labels.get(v)
            if label and label not in seen:
                seen.add(label)
                result.append(label)
        return result

    def _resolve_label_set(self, field: dict) -> list[str]:
        """bool 为 1 的 source → 对应的 name。"""
        result: list[str] = []
        for src in field.get("sources", []):
            if self._raw.get(src["id"], 0) > 0:
                name = src.get("name", "")
                if name:
                    result.append(name)
        return result


def _load_variant(variant: str) -> dict[int, str]:
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute(
            """SELECT value, (label)."zhCN"
               FROM tag_enum WHERE variant = %s""",
            (variant,),
        )
        return {r[0]: r[1] for r in cur.fetchall()}
    finally:
        conn.close()


class CardRecord:
    """单卡快照——所有属性 @cached_property，首次访问自动加载并缓存。

    card = CardRecord(48198, 320)
    card.classes     # → ["法师"]（PG 查询只发生一次）
    card.races       # → []（走缓存链）
    card.tag_val(48) # → 7
    """

    def __init__(self, dbf_id: int, version_id: int) -> None:
        self.dbf_id = dbf_id
        self.version_id = version_id

    # ── 数据库查询层 ──

    @cached_property
    def _raw_tags(self) -> dict[int, int]:
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute(
                """SELECT tag_id, origin_value
                   FROM card_tag
                   WHERE dbf_id = %s AND version_id = %s""",
                (self.dbf_id, self.version_id),
            )
            return {row[0]: int(row[1]) for row in cur.fetchall()}
        finally:
            conn.close()

    @cached_property
    def _labels(self) -> _LabelResolver:
        return _LabelResolver(self._raw_tags)

    @cached_property
    def _tag_names(self) -> dict[int, str]:
        tag_meta = tag_registry.data.get("tags", {})
        return {
            tid: tag_meta.get(str(tid), {}).get("name", "")
            for tid in self._raw_tags
        }

    @cached_property
    def set_id(self) -> int:
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT set_id FROM card_asset_data WHERE m_id = %s AND version_id = %s",
                (self.dbf_id, self.version_id),
            )
            row = cur.fetchone()
            return row[0] if row else 0
        finally:
            conn.close()

    # ── 展示字段 ──

    @cached_property
    def classes(self) -> list[str]:
        if self._raw_tags.get(MULTI_CLASS, 0) > 0:
            multi = self._labels.get(MULTI_CLASS)
            if isinstance(multi, list):
                return [item["label"] for item in multi]
            return []
        single = self._labels.get(CLASS)
        return [single] if single else []

    @cached_property
    def card_type(self) -> str | None:
        return self._labels.get(CARDTYPE)

    @cached_property
    def rarity(self) -> str | None:
        if self._raw_tags.get(RARITY, 0) > 0:
            return self._labels.get(RARITY)

    @cached_property
    def races(self) -> list[str]:
        result: list[str] = []
        primary = self._labels.get(RACE)
        if primary and self._raw_tags.get(RACE, 0) > 0:
            result.append(primary)
        for tid in range(_SECONDARY_RACE_FIRST, _SECONDARY_RACE_LAST + 1):
            if self._raw_tags.get(tid, 0) > 0:
                name = self._tag_names.get(tid, "")
                if name.startswith(_SECONDARY_RACE_PREFIX):
                    result.append(name[len(_SECONDARY_RACE_PREFIX):])
        return result

    @cached_property
    def spell_school(self) -> str | None:
        if self._raw_tags.get(SPELL_SCHOOL, 0) > 0:
            return self._labels.get(SPELL_SCHOOL)

    # ── 辅助 ──

    @cached_property
    def card_type_id(self) -> int:
        return self._raw_tags.get(CARDTYPE, 0)

    @cached_property
    def is_bg_minion(self) -> bool:
        return self.card_type_id == MINION and (
            self._raw_tags.get(TECH_LEVEL, 0) > 0 or self.set_id == BG_SET_ID
        )

    @cached_property
    def composites(self) -> _CompositeResolver:
        return _CompositeResolver(self._raw_tags)

    def tag_val(self, tag_id: int) -> int:
        return self._raw_tags.get(tag_id, 0)


# ── 静态工具 ──

def _parse_bitfield(val: int, labels: dict[int, str]) -> list[dict] | None:
    bits: list[dict] = []
    v = val
    for enum_val, label in sorted(labels.items()):
        if enum_val <= 0:
            continue
        bit_val = 1 << (enum_val - 1)
        if (v & bit_val) == bit_val:
            bits.append({"label": label, "bit": bit_val})
            v &= ~bit_val
    if v:
        bits.append({"label": None, "bit": v})
    return bits if bits else None
