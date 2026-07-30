"""CardRecord — 单卡数据快照，按需加载 + 全缓存。

CardRecord(dbf_id, version_id) 后，首次访问任意属性时自动从 PG 加载并缓存。
所有卡牌详情 API 的数据都从这里获取。
"""

from __future__ import annotations

from functools import cached_property
from typing import Any, NamedTuple

from src.infra.builder_type_registry import get_builder_type_names
from src.infra.enum_extractor import enum_extractor
from src.infra.locale_text import LOCALES, locale_to_dict
from src.infra.paths import paths
from src.infra.pg import connect
from src.server.infra.card_asset_registry import card_asset_registry
from src.server.infra.game_tag import CardSet, CardType, GameTag
from src.server.infra.keyword_text import keyword_text
from src.server.infra.set_registry import set_registry
from src.server.infra.tag_enum import tag_enum
from src.server.infra.tag_registry import tag_registry
from .composite import Composites
from .special import SpecialFields

# ── 图片路径 ──
_IMAGES_DIR = paths.root() / "artifacts" / "card_images" / "current"


class TagValue(NamedTuple):
    """单条 card_tag 行的值部分。"""
    origin_value: int
    is_power_keyword: bool
    is_reference: bool


_ZERO_TAG = TagValue(0, False, False)


def _resolve_label(tag_id: int, value: int) -> list | str | None:
    """将 tag 值翻译为人类可读 label（enum → str, bitfield → list[dict]）。"""
    meta = tag_registry.data.get("tags", {}).get(str(tag_id), {})
    tag_type = meta.get("type", "")
    variant = meta.get("enum_ref") or meta.get("bit_enum", "")
    if not variant:
        return None
    if tag_type == "bitfield":
        return tag_enum.parse_bitfield(variant, value)
    return tag_enum.get_label(variant, value)


class CardRecord:
    """单卡快照——所有属性 @cached_property，首次访问自动加载并缓存。

    card = CardRecord(48198, 320)               # 自己管理连接
    card = CardRecord(48198, 320, conn=conn)    # 共享外部连接（不关闭）
    """

    def __init__(self, dbf_id: int, version_id: int, conn=None) -> None:
        self.dbf_id = dbf_id
        self.version_id = version_id
        self._conn = conn

    def _get_conn(self):
        """返回可用连接。外部传入时复用；否则新建。"""
        if self._conn is not None:
            return self._conn, False
        return connect(), True

    # ── 数据层：独立 PG 查询，@cached_property ──

    @cached_property
    def raw_tags(self) -> dict[int, TagValue]:
        """tag_id → TagValue(origin_value, is_power_keyword, is_reference)."""
        conn, close = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                """SELECT tag_id, origin_value, is_power_keyword, is_reference
                   FROM card_tag
                   WHERE dbf_id = %s AND version_id = %s""",
                (self.dbf_id, self.version_id),
            )
            return {row[0]: TagValue(int(row[1]), bool(row[2]), bool(row[3])) for row in cur.fetchall()}
        finally:
            if close:
                conn.close()

    @cached_property
    def asset(self) -> dict[str, Any]:
        """card_asset_data 全列，locale_text → {locale: text}."""
        fields_conf = card_asset_registry.data.get("fields", {})
        conn, close = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT * FROM card_asset_data WHERE m_id = %s AND version_id = %s",
                (self.dbf_id, self.version_id),
            )
            row = cur.fetchone()
            col_index = {d[0]: i for i, d in enumerate(cur.description)}
        finally:
            if close:
                conn.close()

        if row is None:
            return {}

        sorted_fields = sorted(fields_conf.items(), key=lambda kv: kv[1].get("order", 999))
        result: dict[str, Any] = {}
        for field_name, field_info in sorted_fields:
            pg_col = field_name.lower()
            if pg_col in ("version_id",) or pg_col not in col_index:
                continue
            val = row[col_index[pg_col]]
            if field_info.get("type") == "locale_string":
                result[pg_col] = locale_to_dict(val)
            else:
                result[pg_col] = val
        return result

    @cached_property
    def card_text(self) -> dict[str, Any] | None:
        """card_text 行，locale_text → {locale: text}."""
        conn, close = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                """SELECT text_builder_type, raw_text, html_text, export_text, plain_text
                   FROM card_text
                   WHERE dbf_id = %s AND version_id = %s""",
                (self.dbf_id, self.version_id),
            )
            row = cur.fetchone()
        finally:
            if close:
                conn.close()

        if row is None:
            return None

        btype_names = get_builder_type_names()
        builder_name = ""
        if not enum_extractor.is_error(btype_names):
            builder_name = btype_names.get(row[0], "")

        return {
            "text_builder_type": row[0],
            "text_builder_name": builder_name,
            "raw_text": locale_to_dict(row[1]),
            "html_text": locale_to_dict(row[2]),
            "export_text": locale_to_dict(row[3]),
            "plain_text": locale_to_dict(row[4]),
        }

    @cached_property
    def set_info(self) -> dict[str, Any] | None:
        row = set_registry.get(self.set_id)
        if row is None:
            return None
        names = set_registry.name(self.set_id)
        return {
            "is_wild": row["is_wild"],
            "is_standard": row["is_standard"],
            "enum_name": row.get("enum_name") or "",
            "release_order": row.get("release_order") or 0,
            "is_collectible": row.get("is_collectible") or False,
            "is_expansion": row.get("is_expansion") or False,
            "craftable_when_wild": row.get("craftable_when_wild") or False,
            "set_filter_event": row.get("set_filter_event") or "",
            "standard_event": row.get("standard_event") or "",
            "name": names,
        }

    @cached_property
    def version_name(self) -> str:
        conn, close = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute("SELECT version_name FROM version WHERE id = %s", (self.version_id,))
            row = cur.fetchone()
            return row[0] if row else ""
        finally:
            if close:
                conn.close()

    @cached_property
    def first_seen_version(self) -> str:
        conn, close = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                """SELECT v.version_name FROM card_asset_data ca
                   JOIN version v ON v.id = ca.version_id
                   WHERE ca.m_id = %s ORDER BY ca.version_id ASC LIMIT 1""",
                (self.dbf_id,),
            )
            row = cur.fetchone()
            return row[0] if row else ""
        finally:
            if close:
                conn.close()

    @cached_property
    def images(self) -> dict[str, bool]:
        d = self.dbf_id
        return {
            "normal": (_IMAGES_DIR / f"{d}.webp").exists(),
            "hero": (_IMAGES_DIR / f"{d}_hero.webp").exists(),
            "bgs": (_IMAGES_DIR / f"{d}_bgs.webp").exists(),
        }

    @cached_property
    def counterparts(self) -> list[int]:
        conn, close = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                """SELECT tgt_dbf_id FROM card_counterpart WHERE src_dbf_id = %s
                   UNION
                   SELECT src_dbf_id FROM card_counterpart WHERE tgt_dbf_id = %s""",
                (self.dbf_id, self.dbf_id),
            )
            return [r[0] for r in cur.fetchall()]
        finally:
            if close:
                conn.close()

    @cached_property
    def related(self) -> list[int]:
        conn, close = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                """SELECT tgt_dbf_id FROM card_related WHERE src_dbf_id = %s
                   UNION
                   SELECT src_dbf_id FROM card_related WHERE tgt_dbf_id = %s""",
                (self.dbf_id, self.dbf_id),
            )
            return [r[0] for r in cur.fetchall()]
        finally:
            if close:
                conn.close()

    # ── 便捷属性 ──

    @property
    def guid(self) -> str:
        return self.asset.get("m_noteminiguid", "") or ""

    @property
    def name(self) -> dict[str, str]:
        return self.asset.get("m_name", {loc: "" for loc in LOCALES})

    @cached_property
    def set_id(self) -> int | None:
        conn, close = self._get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT set_id FROM card_set WHERE dbf_id = %s AND version_id = %s",
                (self.dbf_id, self.version_id),
            )
            row = cur.fetchone()
            return row[0] if row else None
        finally:
            if close:
                conn.close()

    # ── 便捷判断 ──

    def get_origin_tag(self, tag_id: int) -> int:
        v = self.raw_tags.get(tag_id)
        return v.origin_value if v else 0

    def exists(self, tag_id: int) -> bool:
        """tag 是否存在于 raw_tags（值可能为 0，区别于 get_tag 的 falsy 判断）。"""
        return tag_id in self.raw_tags

    def get_ref_tag(self, tag_id: int) -> int:
        v = self.raw_tags.get(tag_id)
        return v.origin_value if v and v.is_reference else 0

    def get_tag(self, tag_id: int) -> int:
        v = self.raw_tags.get(tag_id)
        return v.origin_value if v and (not v.is_reference or v.is_power_keyword) else 0

    def has_origin_tag(self, tag_id: int) -> bool:
        return self.get_origin_tag(tag_id) > 0

    def has_ref_tag(self, tag_id: int) -> bool:
        return self.get_ref_tag(tag_id) > 0

    def has_tag(self, tag_id: int) -> bool:
        return self.get_tag(tag_id) > 0

    @cached_property
    def keywords(self) -> list[dict[str, str]]:
        """关键字统一入口。返回 [{name, type}]，type ∈ {具有, 引用, 具有+引用}。

        具有   — is_power_keyword，卡牌自身拥有该关键字
        引用   — is_reference，卡牌文本中引用了该关键字（但自身不一定有）
        具有+引用 — 两者都 true
        """
        result: list[dict[str, str]] = []
        for tid in keyword_text.ids():
            has = self.has_tag(tid)
            ref = self.has_ref_tag(tid)
            if not has and not ref:
                continue
            name = keyword_text.get_name(tid)
            if not name:
                continue
            if has and ref:
                kw_type = "具有+引用"
            elif has:
                kw_type = "具有"
            else:
                kw_type = "引用"
            result.append({"name": name, "type": kw_type})
        return result

    @property
    def is_bg_minion(self) -> bool:
        return (
            self.get_tag(GameTag.CARD_TYPE) == CardType.MINION
            and (self.has_tag(GameTag.TECH_LEVEL) or self.set_id == CardSet.BATTLEGROUNDS)
        )

    # ── 资源访问器 ──

    @cached_property
    def composite(self) -> Composites:
        return Composites(self)

    @cached_property
    def special(self) -> SpecialFields:
        return SpecialFields(self)

    # ── 展示层 ──

    @cached_property
    def stats(self) -> list[dict[str, Any]]:
        from ..display.stats import build_stats
        return build_stats(self)

    @cached_property
    def identity(self) -> list[dict[str, Any]]:
        from ..display.identity import build_identity
        return build_identity(self)

    # ── 标签富化 ──

    @cached_property
    def tags(self) -> list[dict[str, Any]]:
        tag_meta = tag_registry.data.get("tags", {})
        result: list[dict[str, Any]] = []
        for tid, tag in self.raw_tags.items():
            tid_str = str(tid)
            meta = tag_meta.get(tid_str, {})
            tag_type = meta.get("type", "unknown")
            result.append({
                "id": tid,
                "value": tag.origin_value,
                "is_power_keyword": tag.is_power_keyword,
                "is_reference": tag.is_reference,
                "name": meta.get("game_tag_name", ""),
                "type": tag_type,
                "enum_ref": meta.get("enum_ref") or None,
                "bit_enum": meta.get("bit_enum") or None,
                "display_name": meta.get("name", ""),
                "value_label": _resolve_label(tid, tag.origin_value),
            })
        return result
