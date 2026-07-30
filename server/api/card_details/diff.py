"""CardDiff — structured comparison of two CardRecord instances.

Each diff section is a @cached_property.  Only differences are returned;
unchanged fields are omitted.  The *locale* parameter controls which locale
is compared for locale_text / card_text fields (default ``"zhCN"``).
"""

from functools import cached_property
from typing import Any, NamedTuple

from src.infra.locale_text import LOCALES
from src.server.infra.card_asset_registry import card_asset_registry
from src.server.infra.set_registry import set_registry
from src.server.infra.tag_enum import tag_enum
from src.server.infra.tag_registry import tag_registry
from .record import CardRecord


class _TagMeta(NamedTuple):
    game_tag_name: str
    display_name: str
    tag_type: str
    enum_ref: str
    bit_enum: str


def _tag_meta(tag_id: int) -> _TagMeta:
    meta = tag_registry.data.get("tags", {}).get(str(tag_id), {})
    return _TagMeta(
        game_tag_name=meta.get("game_tag_name", ""),
        display_name=meta.get("name", ""),
        tag_type=meta.get("type", "unknown"),
        enum_ref=meta.get("enum_ref") or "",
        bit_enum=meta.get("bit_enum") or "",
    )


def _resolve_label(tag_id: int, value: int | None) -> str | None:
    """Resolve a single tag value to human-readable label."""
    if value is None:
        return None
    meta = _tag_meta(tag_id)
    variant = meta.enum_ref or meta.bit_enum
    if not variant:
        return None
    if meta.tag_type == "bitfield":
        bits = tag_enum.parse_bitfield(variant, value)
        return " | ".join(b["label"] for b in bits) if bits else None
    label = tag_enum.get_label(variant, value)
    return label if label else None


class CardDiff:
    """Structured diff between two versions of the same card.

    ``left`` is the *target* version (typically newer), ``right`` is the
    *baseline* version (typically older).  Values are reported as
    ``old_value`` → ``new_value`` where "old" = right, "new" = left.
    """

    def __init__(
        self,
        left: CardRecord,
        right: CardRecord,
        locale: str = "zhCN",
    ) -> None:
        self.left = left
        self.right = right
        self.locale = locale
        # Build case-insensitive lookup: PG columns are lowercase,
        # card_asset_registry keys are camelCase.
        self._locale_fields: set[str] = {
            k.lower()
            for k, v in card_asset_registry.data.get("fields", {}).items()
            if v.get("type") == "locale_string"
        }

    # ── helpers ──

    def _extract_locale(self, value: Any) -> Any:
        """If *value* is a locale dict, return the entry for *self.locale*."""
        if isinstance(value, dict) and any(k in value for k in LOCALES):
            return value.get(self.locale, "")
        return value

    def _field_is_locale(self, field_name: str) -> bool:
        return field_name.lower() in self._locale_fields

    # ── diff sections ──

    @cached_property
    def tags(self) -> list[dict[str, Any]]:
        """All tags from both versions.  ``changed=True`` marks differences."""
        all_ids = set(self.left.raw_tags) | set(self.right.raw_tags)
        result: list[dict[str, Any]] = []

        for tid in sorted(all_ids):
            lt = self.left.raw_tags.get(tid)
            rt = self.right.raw_tags.get(tid)
            l_val = lt.origin_value if lt else None
            r_val = rt.origin_value if rt else None
            changed = l_val != r_val

            meta = _tag_meta(tid)
            result.append({
                "tag_id": tid,
                "name": meta.game_tag_name,
                "display_name": meta.display_name,
                "type": meta.tag_type,
                "changed": changed,
                "old_value": r_val,
                "new_value": l_val,
                "old_label": _resolve_label(tid, r_val),
                "new_label": _resolve_label(tid, l_val),
            })

        return result

    @cached_property
    def asset(self) -> list[dict[str, Any]]:
        """All asset-data fields from both versions.  ``changed=True`` marks differences.

        locale_text fields are compared in *self.locale* only.
        """
        la = self.left.asset
        ra = self.right.asset
        all_keys = set(la) | set(ra)
        result: list[dict[str, Any]] = []

        for key in sorted(all_keys):
            lv = la.get(key)
            rv = ra.get(key)

            if self._field_is_locale(key):
                lv = self._extract_locale(lv)
                rv = self._extract_locale(rv)

            result.append({
                "field": key,
                "changed": lv != rv,
                "old_value": rv,
                "new_value": lv,
            })

        return result

    @cached_property
    def text(self) -> list[dict[str, Any]]:
        """All card-text fields from both versions.  ``changed=True`` marks differences."""
        lt = self.left.card_text
        rt = self.right.card_text

        if lt is None and rt is None:
            return []

        text_fields = ["raw_text", "html_text", "export_text", "plain_text"]
        result: list[dict[str, Any]] = []

        # Text body fields
        for field in text_fields:
            lv = self._extract_locale(lt.get(field)) if lt else ""
            rv = self._extract_locale(rt.get(field)) if rt else ""
            result.append({
                "field": field,
                "locale": self.locale,
                "changed": lv != rv,
                "old_value": rv,
                "new_value": lv,
            })

        # text_builder_type
        lt_btype = lt.get("text_builder_type") if lt else None
        rt_btype = rt.get("text_builder_type") if rt else None
        result.append({
            "field": "text_builder_type",
            "locale": None,
            "changed": lt_btype != rt_btype,
            "old_value": rt_btype,
            "new_value": lt_btype,
            "old_label": rt.get("text_builder_name", "") if rt else "",
            "new_label": lt.get("text_builder_name", "") if lt else "",
        })

        return result

    @cached_property
    def set(self) -> dict[str, Any]:
        """Set-assignment comparison.  ``changed=True`` marks differences."""
        ls = self.left.set_id
        rs = self.right.set_id
        result: dict[str, Any] = {
            "changed": ls != rs,
            "old_set_id": rs,
            "new_set_id": ls,
        }
        result["old_name"] = set_registry.name(rs, self.locale) if rs is not None else None
        result["new_name"] = set_registry.name(ls, self.locale) if ls is not None else None
        return result

    @cached_property
    def has_changes(self) -> bool:
        return any(
            d.get("changed", False)
            for d in (*self.tags, *self.asset, *self.text)
        ) or self.set.get("changed", False)
