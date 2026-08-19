"""tag value → human-readable label via tag_registry + tag_enum.

Consolidates the 4 copies of _resolve_label / _resolve previously scattered
across api/card_details/{api,record/card,diff,display/identity}.py.
"""

from __future__ import annotations

from typing import Any

from src.server.infra.tag_enum import tag_enum
from src.server.infra.tag_registry import tag_registry


def resolve_tag_label(tag_id: int, value: int | None) -> str | list[dict[str, Any]] | None:
    """将 tag 值翻译为人类可读 label：enum → str，bitfield → list[dict]。

    value 为 None 时返回 None；tag 无可解析 variant 时也返回 None。
    """
    if value is None:
        return None
    meta = tag_registry.data.get("tags", {}).get(str(tag_id), {})
    tag_type = meta.get("type", "")
    variant = meta.get("enum_ref") or meta.get("bit_enum", "")
    if not variant:
        return None
    if tag_type == "bitfield":
        return tag_enum.parse_bitfield(variant, value)
    return tag_enum.get_label(variant, value)


def resolve_tag_label_joined(tag_id: int, value: int | None) -> str | None:
    """同 resolve_tag_label，但 bitfield 会 join 为 \"A | B | C\" 字符串。"""
    result = resolve_tag_label(tag_id, value)
    if result is None:
        return None
    if isinstance(result, list):
        return " | ".join(b["label"] for b in result) if result else None
    return result
