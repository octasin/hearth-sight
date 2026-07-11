"""Field registry — builds searchable field list and lookup tables from toml configs.

Produces an immutable Registry dataclass at startup.  parse() and build_where()
take this as input — no file I/O or DB access during request handling.
"""

from __future__ import annotations

import logging
import re
import tomllib
from dataclasses import dataclass, field

_logger = logging.getLogger(__name__)
from pathlib import Path
from typing import TYPE_CHECKING

# ── FieldDef ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class FieldDef:
    """A searchable field definition."""

    name: str
    type: str = "number"  # number | enum | boolean | bitfield | string
    source: str = "tag"   # tag | tag_raw | card | card_text | set | special
    tag_id: int | None = None
    aliases: list[str] = field(default_factory=list)
    enum_values: dict[str, str] | None = None  # {value: label} for autocomplete
    bool_kind: str | None = None  # "eq1" | "ge1" — only for type="boolean"
    note: str | None = None
    synthetic: dict | None = None  # expansion rules for synthetic fields
    db_table: str | None = None   # "card_locale" | "card_raw" | "card_text"
    db_column: str | None = None  # "name" | "artist_name" | "raw_text" | "plain_text"


# ── Registry ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Registry:
    """Immutable lookup tables for search parsing and SQL generation.

    Built once at startup from tag_def.toml + set_def.toml.  All dict keys
    are lowercased for case-insensitive matching.
    """

    tag_lookup: dict[str, int]  # name/alias → tag_id
    enum_labels: dict[int, dict[str, int]]  # tag_id → {label_lower: value}
    race_tag_map: dict[int, int]  # race_id → race_tag_id
    set_lookup: dict[str, int]  # set_name_lower → set_id
    set_standard_ids: list[int]
    set_wild_ids: list[int]
    card_fields: dict[str, FieldDef]  # "名称" → FieldDef
    special_fields: dict[str, FieldDef]  # "dbfid" → FieldDef
    fields: list[FieldDef]  # all fields, for /api/search/fields


# ── Hardcoded tag display names (fallback before tag_registry runs) ────────────

_TAG_DISPLAY_NAMES: dict[int, str] = {
    45: "生命值",
    47: "攻击力",
    48: "费用",
    54: "耐久度",
    199: "职业",
    200: "种族",
    202: "类型",
    203: "稀有度",
    292: "护甲",
    321: "可收藏",
    476: "多职业",
    1635: "法术派系",
}

# Tag → metadata key for bitfield type (before tag_def.toml has bit_enum)
_TAG_BITFIELD_MAP: dict[int, str] = {
    476: "class",  # MULTIPLE_CLASSES bitmask → borrows class enum values
}

# Tag → metadata key for enum lookups
_TAG_ENUM_MAP: dict[int, str] = {
    12: "premium",
    199: "class",
    200: "minion_type",
    202: "card_type",
    203: "rarity",
    1635: "spell_school",
}

# Synthetic field rules
_SYNTHETIC_FIELDS: dict[str, dict] = {
    "职业": {"primary": 199, "mode": "bitmask", "multi_tag": 476},
    "种族": {"primary": 200, "mode": "bool_tags", "race_tags": {}},
}

_BOOLEAN_TAGS: set[int] = {321}

# Hardcoded card field display names/aliases — fallback when card_registry.toml
# has empty name. Maps CARD asset field name → (internal_name, [aliases]).
_CARD_DISPLAY_FALLBACK: dict[str, tuple[str, list[str]]] = {
    "m_name":         ("m_name",         ["名称", "name"]),
    "m_shortName":    ("m_shortName",    []),
    "m_textInHand":   ("m_textInHand",   ["模板", "raw_text"]),
    "m_flavorText":   ("m_flavorText",   ["趣味描述", "flavor"]),
    "m_artistName":   ("m_artistName",   ["艺术家", "artist"]),
    "m_howToGetCard": ("m_howToGetCard", []),
}


# ── Builder ───────────────────────────────────────────────────────────────────


def build_registry(
    tag_def_path: Path | None = None,
    set_def_path: Path | None = None,
    card_registry_path: Path | None = None,
) -> Registry:
    """Build the Registry from tag_def.toml, set_def.toml, and card_registry.toml.

    If paths are None, returns a minimal registry with only hardcoded fields
    (useful for testing or before pipelines have run).
    """
    tags: dict[int, dict] = {}
    metadata: dict[str, dict] = {}
    race_tags: dict[int, int] = {}

    if tag_def_path is not None and tag_def_path.exists():
        try:
            with open(tag_def_path, "rb") as f:
                cfg = tomllib.load(f)
        except (OSError, tomllib.TOMLDecodeError) as e:
            raise RuntimeError(f"Failed to read {tag_def_path}: {e}") from e
        metadata = cfg.get("metadata", {})
        tags_raw = cfg.get("tags", {})
        tags = {int(k): v for k, v in tags_raw.items()}
        # Build race_tag_map from tags with race_id
        for tag_id_str, tag_info in tags_raw.items():
            rid = tag_info.get("race_id")
            if rid is not None:
                race_tags[int(rid)] = int(tag_id_str)

    _SYNTHETIC_FIELDS["种族"]["race_tags"] = race_tags

    tag_lookup: dict[str, int] = {}
    enum_labels: dict[int, dict[str, int]] = {}
    fields: list[FieldDef] = []

    # ── Tag fields from tag_def.toml ──
    for tag_id, tag_info in tags.items():
        game_name = tag_info.get("game_tag_name", "")
        display_name = _TAG_DISPLAY_NAMES.get(tag_id, tag_info.get("name", ""))
        if not game_name and not display_name:
            continue

        primary = display_name or game_name.lower()
        aliases = list(dict.fromkeys(tag_info.get("aliases", [])))
        # strip tag{id} from aliases — tag{id} is a raw entry, not a field alias

        ftype = _resolve_type(tag_id, metadata)
        enum_vals = _resolve_enum_values(tag_id, ftype, metadata)

        # Build enum_labels (label_lower → value, for parser value resolution)
        if ftype == "enum" and enum_vals:
            el: dict[str, int] = {}
            for vid, vlabel in enum_vals.items():
                try:
                    el[vlabel.lower()] = int(vid)
                except (ValueError, TypeError):
                    _logger.warning("tag_registry.toml: cannot convert tag %s enum value id=%r to int, skipping", tag_id, vid)
            enum_labels[tag_id] = el

        # Synthetic field
        note = None
        synthetic = None
        if display_name and display_name in _SYNTHETIC_FIELDS:
            sinfo = _SYNTHETIC_FIELDS[display_name]
            synthetic = sinfo
            if sinfo["mode"] == "bitmask":
                note = f"合成字段: tag{tag_id} + tag{sinfo['multi_tag']}"
            elif sinfo["mode"] == "bool_tags":
                note = f"合成字段: tag{tag_id} + {len(sinfo.get('race_tags', {}))}种族tag"

        fd = FieldDef(
            name=primary,
            aliases=aliases,
            type=ftype,
            source="tag",
            tag_id=tag_id,
            enum_values=enum_vals,
            bool_kind=_resolve_bool_kind(tag_id, tags) if ftype == "boolean" else None,
            note=note,
            synthetic=synthetic,
        )
        fields.append(fd)

        # Add to tag_lookup
        tag_lookup[primary.lower()] = tag_id
        for alias in aliases:
            tag_lookup[alias.lower()] = tag_id

    # ── Tags known to us but missing from tag_def.toml (fallback) ──
    known_tag_ids = set(tags.keys())
    for tag_id in sorted(_TAG_DISPLAY_NAMES):
        if tag_id in known_tag_ids:
            continue
        display_name = _TAG_DISPLAY_NAMES[tag_id]
        ftype = _resolve_type(tag_id, metadata)
        enum_vals = _resolve_enum_values(tag_id, ftype, metadata)
        if ftype == "enum" and enum_vals:
            el = {}
            for vid, vlabel in enum_vals.items():
                try:
                    el[vlabel.lower()] = int(vid)
                except (ValueError, TypeError):
                    _logger.warning("tag_registry.toml: cannot convert tag %s enum value id=%r to int, skipping", tag_id, vid)
            enum_labels[tag_id] = el

        fd = FieldDef(
            name=display_name,
            aliases=[],
            type=ftype,
            source="tag",
            tag_id=tag_id,
            enum_values=enum_vals,
        )
        fields.append(fd)
        tag_lookup[display_name.lower()] = tag_id

    # ── Raw tag{id} entries for direct numeric access ─────────────────────────
    # All known tag IDs get a tag{id} → tag_id mapping with source="tag_raw".
    # These bypass enum label resolution and synthetic expansion.
    all_tag_ids = set(tags.keys()) | set(_TAG_DISPLAY_NAMES.keys())
    for tag_id in all_tag_ids:
        raw_fd = FieldDef(
            name=f"tag{tag_id}",
            aliases=[],
            type="number",
            source="tag_raw",
            tag_id=tag_id,
        )
        # Only add if not already in fields (regular tag takes priority for display name)
        fields.append(raw_fd)
        tag_lookup[f"tag{tag_id}"] = tag_id

    # ── Card fields from card_registry.toml ──
    card_fields: dict[str, FieldDef] = {}

    if card_registry_path is not None and card_registry_path.exists():
        try:
            with open(card_registry_path, "rb") as f:
                card_cfg = tomllib.load(f)
        except (OSError, tomllib.TOMLDecodeError) as e:
            raise RuntimeError(f"Failed to read {card_registry_path}: {e}") from e

        for field_key, info in card_cfg.get("fields", {}).items():
            db_table, db_column = _parse_storage(info.get("storage", ""))
            if db_table is None:
                continue  # JSONB or unparseable

            # Resolve display name and aliases
            toml_name = info.get("name", "")
            toml_aliases = list(info.get("aliases", []))
            fallback = _CARD_DISPLAY_FALLBACK.get(field_key)
            if fallback:
                internal_name, hardcoded_aliases = fallback
                aliases = list(dict.fromkeys(toml_aliases + hardcoded_aliases))
                if toml_name and toml_name not in aliases:
                    aliases.insert(0, toml_name)
            else:
                if not toml_name:
                    continue  # no display name anywhere, skip
                internal_name = field_key
                aliases = list(dict.fromkeys([toml_name] + toml_aliases))

            if db_table == "card_text":
                source = "card_text"
            else:
                source = "card"

            fd = FieldDef(
                name=internal_name,
                type="string",
                source=source,
                aliases=aliases,
                db_table=db_table,
                db_column=db_column,
            )
            card_fields[fd.name.lower()] = fd
            for a in fd.aliases:
                card_fields[a.lower()] = fd
            fields.append(fd)
    else:
        # Fallback: no card_registry.toml available
        _fallback_card_defs = [
            FieldDef(name="m_name", aliases=["名称", "name"], type="string", source="card",
                     db_table="card_locale", db_column="name"),
            FieldDef(name="m_textInHand", aliases=["模板", "raw_text"], type="string", source="card_text",
                     db_table="card_text", db_column="raw_text"),
            FieldDef(name="m_flavorText", aliases=["趣味描述", "flavor"], type="string", source="card",
                     db_table="card_locale", db_column="flavor_text"),
            FieldDef(name="m_artistName", aliases=["艺术家", "artist"], type="string", source="card",
                     db_table="card_raw", db_column="artist_name"),
            FieldDef(name="m_howToGetCard", aliases=[], type="string", source="card",
                     db_table="card_locale", db_column="how_to_get"),
        ]
        for fd in _fallback_card_defs:
            card_fields[fd.name.lower()] = fd
            for a in fd.aliases:
                card_fields[a.lower()] = fd
            fields.append(fd)

    # ── Card text (rendered) ──
    ct = FieldDef(name="描述", aliases=["text"], type="string", source="card_text",
                  db_table="card_text", db_column="plain_text")
    fields.append(ct)
    card_fields[ct.name.lower()] = ct
    for a in ct.aliases:
        card_fields[a.lower()] = ct

    # ── Set fields ──
    set_lookup: dict[str, int] = {}
    set_standard_ids: list[int] = []
    set_wild_ids: list[int] = []
    set_values: dict[str, str] = {}

    if set_def_path is not None and set_def_path.exists():
        try:
            with open(set_def_path, "rb") as f:
                sdef = tomllib.load(f)
        except (OSError, tomllib.TOMLDecodeError) as e:
            raise RuntimeError(f"Failed to read {set_def_path}: {e}") from e
        sets_section = sdef.get("set", {})
        for set_id_str, set_info in sets_section.items():
            sid = int(set_id_str)
            sname = set_info.get("name", "") or set_info.get("enum_name", "") or set_id_str
            set_lookup[sname.lower()] = sid
            set_values[set_id_str] = sname
            if set_info.get("is_standard"):
                set_standard_ids.append(sid)
            if set_info.get("is_wild"):
                set_wild_ids.append(sid)

    fields.extend([
        FieldDef(name="set_id", aliases=[], type="number", source="set"),
        FieldDef(name="系列", aliases=["set", "cardset"], type="enum", source="set",
                 enum_values=set_values),
        FieldDef(name="is_standard", aliases=[], type="boolean", source="set"),
        FieldDef(name="is_wild", aliases=[], type="boolean", source="set"),
    ])

    # ── Special fields ──
    special_fields: dict[str, FieldDef] = {}
    for fd in [
        FieldDef(name="dbfid", aliases=["dbf_id", "id"], type="number", source="special"),
        FieldDef(name="guid", aliases=[], type="string", source="special"),
    ]:
        special_fields[fd.name.lower()] = fd
        for a in fd.aliases:
            special_fields[a.lower()] = fd
        fields.append(fd)

    return Registry(
        tag_lookup=tag_lookup,
        enum_labels=enum_labels,
        race_tag_map=race_tags,
        set_lookup=set_lookup,
        set_standard_ids=set_standard_ids,
        set_wild_ids=set_wild_ids,
        card_fields=card_fields,
        special_fields=special_fields,
        fields=fields,
    )


def _resolve_bool_kind(tag_id: int, tags: dict) -> str | None:
    """Read bool_kind from tag_def.toml, default to "eq1"."""
    tag_info = tags.get(tag_id, {})
    return tag_info.get("bool_kind") or "eq1"


def _resolve_type(tag_id: int, metadata: dict) -> str:
    if tag_id in _BOOLEAN_TAGS:
        return "boolean"
    if tag_id in _TAG_BITFIELD_MAP:
        return "bitfield"
    if tag_id in _TAG_ENUM_MAP:
        enum_key = _TAG_ENUM_MAP[tag_id]
        if enum_key in metadata and "values" in metadata[enum_key]:
            return "enum"
    return "number"


def _resolve_enum_values(
    tag_id: int, ftype: str, metadata: dict
) -> dict[str, str] | None:
    if ftype not in ("enum", "bitfield"):
        return None
    if ftype == "bitfield":
        enum_key = _TAG_BITFIELD_MAP.get(tag_id)
    else:
        enum_key = _TAG_ENUM_MAP.get(tag_id)
    if not enum_key:
        return None
    meta = metadata.get(enum_key, {})
    vals = dict(meta.get("fallback", {}))
    vals.update(meta.get("values", {}))
    return {str(k): str(v) for k, v in vals.items()} if vals else None


_IDENTIFIER_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")


def _is_identifier(s: str) -> bool:
    return bool(_IDENTIFIER_RE.match(s))


def _parse_storage(storage: str) -> tuple[str | None, str | None]:
    """Parse storage path (e.g. 'card_locale.name') into (db_table, db_column).

    Returns (None, None) for JSONB paths (card_raw.data.*) which are not
    directly queryable in the current SQL architecture.  Also rejects values
    that are not valid SQL identifiers (defense-in-depth against tampered TOML).
    """
    parts = storage.split(".", 1)
    if len(parts) != 2:
        return None, None
    table, rest = parts
    if table == "card_raw" and rest.startswith("data."):
        return None, None
    if not _is_identifier(table) or not _is_identifier(rest):
        return None, None
    return table, rest
