"""Search field resolver — field name → search type + context.

Pure functions: given a field name string, determine what kind of
search condition it maps to (tag, card_asset, composite, special).
"""

from __future__ import annotations

import re
from typing import Any

from src.server.infra.card_asset_registry import card_asset_registry as _car
from src.server.infra.composite_registry import composite_registry as _cr
from src.server.infra.special_field_registry import special_field_registry as _sfr
from src.server.infra.tag_registry import tag_registry as _tr


class _FieldResolved:
    """字段名 → 搜索 type + 上下文信息的解析结果。"""

    def __init__(
        self,
        cond_type: str,
        *,
        tag_id: int | None = None,
        db_column: str | None = None,
        composite_label: str | None = None,
        sources: list[dict[str, Any]] | None = None,
        field_key: str | None = None,
    ):
        self.cond_type = cond_type
        self.tag_id = tag_id
        self.db_column = db_column
        self.composite_label = composite_label
        self.sources = sources
        self.field_key = field_key


def _resolve_field(name: str) -> _FieldResolved | None:
    """按优先级解析字段名 → _FieldResolved。

    顺序: tag_raw(tag{id}) → tag → card_asset → composite → special
    """
    lower = name.lower()

    # 0. tag{id} → tag_raw.number
    m = re.match(r'^tag(\d+)$', lower)
    if m:
        return _FieldResolved("tag_raw.number", tag_id=int(m.group(1)))

    # 1. tag_registry
    tag_id = _tr.find_tag(name)
    if tag_id is not None:
        tag_meta = _tr.data["tags"].get(str(tag_id), {})
        tag_type = tag_meta.get("type", "unknown")

        # type → search condition type
        if tag_type == "bool":
            return _FieldResolved("tag.boolean", tag_id=tag_id)
        elif tag_type == "enum":
            return _FieldResolved("tag.enum", tag_id=tag_id)
        elif tag_type == "bitfield":
            return _FieldResolved("tag.bitfield", tag_id=tag_id)
        else:
            # scalar, card_id, deck_id, subset_id, tag_id, unknown
            return _FieldResolved("tag.number", tag_id=tag_id)

    # 2. card_asset_registry
    # 先尝试裸列名（大小写不敏感匹配 PG 列名）
    bare_col = _find_bare_column(name)
    if bare_col is not None:
        field_meta = _car.data["fields"][bare_col]
        asset_type = field_meta.get("type", "string")
        return _FieldResolved(
            _asset_cond_type(asset_type),
            db_column=bare_col,
        )

    field_name = _car.find_field(name)
    if field_name is not None:
        field_meta = _car.data["fields"].get(field_name, {})
        asset_type = field_meta.get("type", "string")
        return _FieldResolved(
            _asset_cond_type(asset_type),
            db_column=field_name,
        )

    # 3. composite_registry
    for f in _cr.data.get("fields", []):
        if f.get("label", "").lower() == lower:
            return _FieldResolved(
                "composite.label",
                composite_label=f["label"],
                sources=f.get("sources", []),
            )

    # 4. special_field_registry
    for field_key, finfo in _sfr.data.get("fields", {}).items():
        if finfo.get("label", "").lower() == lower:
            return _resolve_special(field_key, finfo)
        for alias in finfo.get("aliases", []):
            if alias.lower() == lower:
                return _resolve_special(field_key, finfo)

    return None


def _find_bare_column(name: str) -> str | None:
    """大小写不敏感匹配 card_asset_data 裸列名。未找到返回 None。"""
    lower = name.lower()
    for col in _car.data.get("fields", {}):
        if col.lower() == lower:
            return col
    return None


def _asset_cond_type(asset_type: str) -> str:
    """card_asset type → Condition type。"""
    if asset_type == "locale_string":
        return "card_asset.locale_string"
    elif asset_type == "number":
        return "card_asset.number"
    else:
        return "card_asset.string"


def _resolve_special(field_key: str, _finfo: dict) -> _FieldResolved:
    """special field → Condition type 映射。"""
    if field_key in ("classes", "race", "keywords", "ref_keywords", "set"):
        return _FieldResolved(f"special.{field_key}", field_key=field_key)
    elif field_key in ("standard", "wild"):
        return _FieldResolved(f"special.{field_key}", field_key=field_key)
    elif field_key == "plain_text":
        return _FieldResolved("special.plain_text", field_key=field_key)
    # fallback
    return _FieldResolved(f"special.{field_key}", field_key=field_key)
