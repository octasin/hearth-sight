"""Composite field editor API — CRUD composites.toml + source autocomplete."""

import re
import tomllib
from functools import cached_property
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from .deps import require_auth

from src.infra.paths import paths
from src.server.infra.toml_store import TomlStore

router = APIRouter(prefix="/api")

_TAG_REGISTRY_PATH = paths.root() / "config" / "tag_registry.toml"
_CARD_ASSET_REGISTRY_PATH = paths.root() / "config" / "card_asset_registry.toml"


# ── Registry ──

class SchemaRegistry(TomlStore):
    def __init__(self) -> None:
        super().__init__("config/composites.toml")

    @cached_property
    def data(self) -> dict[str, Any]:
        if not self._path.exists():
            self._mtime = 0.0
            self.dirty = False
            return {"fields": {}}
        data = self._read_file()
        self._mtime = self._path.stat().st_mtime
        self.dirty = False
        return data


_schema_registry = SchemaRegistry()


# ── Tag registry (read-only, for autocomplete + validation) ──

def _read_tag_registry() -> dict:
    with open(_TAG_REGISTRY_PATH, "rb") as f:
        return tomllib.load(f)


def _read_card_asset_registry() -> dict:
    if not _CARD_ASSET_REGISTRY_PATH.exists():
        return {}
    with open(_CARD_ASSET_REGISTRY_PATH, "rb") as f:
        return tomllib.load(f)


# ── TOML ↔ JSON translation ──

def _toml_source_to_json(source_raw: Any) -> dict | None:
    """Convert TOML source/sources/special to frontend JSON format.

    Returns None if the field has no data source defined.
    """
    if source_raw is None:
        return None

    if isinstance(source_raw, str):
        return {"kind": "special", "val": source_raw}

    if isinstance(source_raw, dict):
        # single source entry: {source="tag", id=48, default=0}
        return {
            "kind": "tag",
            "entries": [_toml_entry_to_json(source_raw)],
        }

    if isinstance(source_raw, list):
        if not source_raw:
            return None

        # Determine if sources (OR of AND groups) or fills (flat enum_set)
        # sources: [[{...}, {...}], [{...}]] — list of lists
        # fills: [{...}, {...}] — flat list
        if isinstance(source_raw[0], list):
            # OR of AND groups
            return {
                "kind": "sources",
                "groups": [
                    [_toml_entry_to_json(e) for e in group]
                    for group in source_raw
                ],
            }
        else:
            # flat fill list
            return {
                "kind": "fills",
                "entries": [_toml_entry_to_json(e) for e in source_raw],
            }

    return None


def _resolve_tag_name(tag_id: int, tag_reg: dict) -> str:
    """Get display name for a tag: human name > game_tag_name > empty."""
    tag = tag_reg.get("tags", {}).get(str(tag_id), {})
    return tag.get("name") or tag.get("game_tag_name", "")


def _toml_entry_to_json(entry: dict) -> dict:
    """Convert a single source entry to JSON."""
    tag_reg = _read_tag_registry()

    hops = []
    via = entry.get("via", [])

    # Build hop chain: first N hops come from via, last hop is the entry itself
    for v in via:
        tag_id = v["tag"]
        hop = {
            "name": _resolve_tag_name(tag_id, tag_reg),
            "id": tag_id,
            "src": "tag",
        }
        hops.append(hop)
        direction = "<-" if v.get("reverse") else "->"
        hops.append(direction)

    # The source entry's tag
    tag_id = entry["id"]
    src = entry.get("source", "tag")
    if src == "card_data":
        hop = {
            "name": str(tag_id),
            "id": None,
            "src": "card",
            "card_field": str(tag_id),
        }
    else:
        hop = {
            "name": _resolve_tag_name(tag_id, tag_reg),
            "id": tag_id,
            "src": src,
        }
    hops.append(hop)

    # R-box
    r = {}
    if "not" in entry:
        r["not"] = entry["not"]
    if "default" in entry:
        r["default"] = entry["default"]
    if "in" in entry:
        r["op"] = "IN"
        r["val"] = entry["in"]
    elif "ge" in entry and "le" in entry:
        r["op"] = "BETWEEN"
        r["val"] = [entry["ge"], entry["le"]]
    elif "ge" in entry:
        r["op"] = ">="
        r["val"] = entry["ge"]
    elif "le" in entry:
        r["op"] = "<="
        r["val"] = entry["le"]
    if "name" in entry:
        r["name"] = entry["name"]

    return {"hops": hops, "r": r}


def _json_to_toml_field(json_field: dict) -> dict:
    """Convert frontend JSON field to TOML section."""
    toml: dict[str, Any] = {}
    for key in ("label", "type", "aliases", "description", "enum_ref"):
        val = json_field.get(key)
        if val is not None and val != "" and val != []:
            toml[key] = val

    source = json_field.get("source")
    if source:
        kind = source.get("kind")
        if kind == "special":
            toml["special"] = source["val"]
        elif kind == "tag":
            entries = source.get("entries", [])
            if entries:
                toml["source"] = _json_entry_to_toml(entries[0])
        elif kind == "card":
            toml["source"] = {"source": "card_data", "id": source["val"]}
        elif kind == "sources":
            toml["sources"] = [
                [_json_entry_to_toml(e) for e in group]
                for group in source.get("groups", [])
            ]
        elif kind == "fills":
            toml["sources"] = [
                _json_entry_to_toml(e)
                for e in source.get("entries", [])
            ]

    guard = json_field.get("guard")
    if guard:
        toml["guard"] = [
            [_json_entry_to_toml(e) for e in group]
            for group in guard.get("entries", [])
        ]

    return toml


def _json_entry_to_toml(entry: dict) -> dict:
    """Convert a frontend entry (hops + r) to TOML source entry."""
    hops = entry.get("hops", [])
    r = entry.get("r", {}) or {}

    # Separate hops into via chain + final tag
    via = []
    i = 0
    while i < len(hops):
        hop = hops[i]
        if isinstance(hop, str):
            # direction token
            i += 1
            continue
        if i + 1 < len(hops) and isinstance(hops[i + 1], str):
            # This hop has a following direction arrow → it's a via step
            direction = hops[i + 1]
            via_entry: dict[str, Any] = {"tag": hop["id"]}
            if direction == "<-":
                via_entry["reverse"] = True
            via.append(via_entry)
            i += 2
        else:
            # This is the last hop → the source entry
            i += 1

    # The last hop is the source entry
    last_hop = None
    for h in reversed(hops):
        if isinstance(h, dict):
            last_hop = h
            break

    if last_hop is None:
        return {}

    entry_toml: dict[str, Any] = {
        "source": last_hop.get("src", "tag"),
        "id": last_hop["id"],
    }
    if via:
        entry_toml["via"] = via

    # R-box values
    if r.get("not"):
        entry_toml["not"] = True
    if "default" in r:
        entry_toml["default"] = r["default"]
    op = r.get("op")
    val = r.get("val")
    if op and val is not None:
        if op == "IN":
            entry_toml["in"] = val if isinstance(val, list) else [val]
        elif op == "BETWEEN" and isinstance(val, list) and len(val) == 2:
            entry_toml["ge"] = val[0]
            entry_toml["le"] = val[1]
        elif op == ">=":
            entry_toml["ge"] = val
        elif op == "<=":
            entry_toml["le"] = val
        elif op == ">":
            entry_toml["ge"] = val
        elif op == "<":
            entry_toml["le"] = val
        elif op == "=":
            entry_toml["ge"] = val
            entry_toml["le"] = val
        elif op == "HAS":
            entry_toml["in"] = val if isinstance(val, list) else [val]
    if "name" in r:
        entry_toml["name"] = r["name"]

    return entry_toml


# ── Validation ──

def _validate_field(field: dict) -> list[str]:
    """Validate a field definition. Returns list of error messages (empty = ok)."""
    errors = []

    source = field.get("source", {}) or {}
    kind = source.get("kind")

    # source / sources / special mutual exclusion
    if kind not in ("tag", "special", "card", "sources", "fills"):
        errors.append("field must have a valid source (tag/special/card/sources/fills)")
        return errors

    # enum / enum_set must have enum_ref (unless special)
    ftype = field.get("type", "")
    if ftype in ("enum", "enum_set") and kind != "special":
        enum_ref = field.get("enum_ref", "")
        if not enum_ref:
            errors.append(f"type={ftype} requires enum_ref")
        else:
            tag_reg = _read_tag_registry()
            meta = tag_reg.get("metadata", {})
            if enum_ref not in meta:
                valid = [k for k in meta if k.startswith("s_")]
                errors.append(f"enum_ref '{enum_ref}' not found in tag_registry metadata (valid: {', '.join(sorted(valid))})")

    # Validate source tags exist in tag_registry
    tag_reg = _read_tag_registry()
    tags_data = tag_reg.get("tags", {})
    meta = tag_reg.get("metadata", {})

    def _check_tag(tag_id: int, context: str) -> str | None:
        key = str(tag_id)
        if key not in tags_data:
            return f"{context}: tag {tag_id} not found in tag_registry"
        tag_info = tags_data[key]
        # For fill entries in enum_set, verify enum_ref match
        if ftype == "enum_set" and kind == "fills":
            tag_enum_ref = tag_info.get("enum_ref", "")
            field_enum_ref = field.get("enum_ref", "")
            if tag_enum_ref and field_enum_ref and tag_enum_ref != field_enum_ref:
                return f"tag {tag_id} enum_ref '{tag_enum_ref}' != field enum_ref '{field_enum_ref}'"
        return None

    def _walk_entries(entries, ctx):
        for idx, entry in enumerate(entries):
            hops = entry.get("hops", [])
            for hop in hops:
                if isinstance(hop, dict) and hop.get("src") == "tag":
                    err = _check_tag(hop["id"], f"{ctx}[{idx}]")
                    if err:
                        errors.append(err)

    if kind == "tag":
        _walk_entries(source.get("entries", []), "source")
    elif kind == "sources":
        for gi, group in enumerate(source.get("groups", [])):
            _walk_entries(group, f"source.group[{gi}]")
    elif kind == "fills":
        _walk_entries(source.get("entries", []), "source")

    # Validate guard entries
    guard = field.get("guard", {}) or {}
    for gi, group in enumerate(guard.get("entries", [])):
        _walk_entries(group, f"guard[{gi}]")

    return errors


# ── Routes ──

@router.get("/composites")
def list_schema():
    data = _schema_registry.data
    fields_data = data.get("fields", {})
    fields = []
    for col, raw in fields_data.items():
        f = {
            "col": col,
            "label": raw.get("label", ""),
            "type": raw.get("type", ""),
            "aliases": raw.get("aliases", []),
            "description": raw.get("description", ""),
            "enum_ref": raw.get("enum_ref", ""),
        }

        # Parse source
        if "special" in raw:
            f["source"] = {"kind": "special", "val": raw["special"]}
        elif "source" in raw:
            src = raw["source"]
            if isinstance(src, dict) and src.get("source") == "card_data":
                f["source"] = {"kind": "card", "val": src.get("id", "")}
            else:
                f["source"] = _toml_source_to_json(src)
        elif "sources" in raw:
            f["source"] = _toml_source_to_json(raw["sources"])

        # Parse guard
        guard_raw = raw.get("guard")
        if guard_raw:
            if not isinstance(guard_raw, list):
                guard_raw = [guard_raw]
            groups = []
            for g in guard_raw:
                if isinstance(g, list):
                    groups.append([_toml_entry_to_json(e) for e in g])
                else:
                    groups.append([_toml_entry_to_json(g)])
            f["guard"] = {"entries": groups}

        fields.append(f)

    fields.sort(key=lambda f: f["col"])
    return {
        "fields": fields,
        "total": len(fields),
        "metadata": data.get("metadata", {}),
        "tag_types": data.get("tag_types", {}),
    }


@router.get("/composites/{col}")
def get_schema_field(col: str):
    data = _schema_registry.data
    fields_data = data.get("fields", {})
    if col not in fields_data:
        raise HTTPException(404, f"field '{col}' not found")
    # Reuse list logic via full list + filter
    result = list_schema()
    for f in result["fields"]:
        if f["col"] == col:
            return f
    raise HTTPException(404, f"field '{col}' not found")


@router.put("/composites/{col}", dependencies=[Depends(require_auth)])
async def put_schema_field(col: str, request: Request):
    """Create or update a field definition."""
    import json as _json
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, "invalid JSON body")

    if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]*$", col):
        raise HTTPException(400, f"invalid column name: '{col}' (must be PG-safe ASCII identifier)")

    # Construct full field from body
    field = {k: v for k, v in body.items()}
    field["col"] = col

    # Validate
    errors = _validate_field(field)
    if errors:
        raise HTTPException(400, {"detail": errors})

    # Write
    data = _schema_registry.data
    if "fields" not in data:
        data["fields"] = {}
    if "tag_types" not in data:
        data["tag_types"] = {}

    # Update tag_types from source entries
    def _collect_tag_ids(source_json, ids_set):
        if not source_json:
            return
        kind = source_json.get("kind")
        if kind == "tag":
            for entry in source_json.get("entries", []):
                for hop in entry.get("hops", []):
                    if isinstance(hop, dict) and hop.get("src") == "tag":
                        ids_set.add(hop["id"])
        elif kind == "sources":
            for group in source_json.get("groups", []):
                for entry in group:
                    for hop in entry.get("hops", []):
                        if isinstance(hop, dict) and hop.get("src") == "tag":
                            ids_set.add(hop["id"])
        elif kind == "fills":
            for entry in source_json.get("entries", []):
                for hop in entry.get("hops", []):
                    if isinstance(hop, dict) and hop.get("src") == "tag":
                        ids_set.add(hop["id"])

    tag_ids: set[int] = set()
    _collect_tag_ids(body.get("source"), tag_ids)
    _collect_tag_ids(body.get("guard"), tag_ids)

    # Resolve tag types
    tag_reg = _read_tag_registry()
    for tid in tag_ids:
        tag_info = tag_reg.get("tags", {}).get(str(tid), {})
        ttype = tag_info.get("type", "unknown")
        # Map tag_registry type names to card_schema type names
        type_map = {
            "scalar": "number", "bool": "boolean", "enum": "enum",
            "bitfield": "bitfield", "card_id": "card_id", "deck_id": "deck_id",
            "subset_id": "subset_id", "tag_id": "tag_id", "entity_id": "id",
            "unknown": "number",
        }
        mapped = type_map.get(ttype, "number")
        data["tag_types"][str(tid)] = mapped

    # Serialize to TOML format
    toml_field = _json_to_toml_field(field)
    data["fields"][col] = toml_field

    _schema_registry.save()
    return {"ok": True, "col": col}


@router.delete("/composites/{col}", dependencies=[Depends(require_auth)])
def delete_schema_field(col: str):
    data = _schema_registry.data
    if col not in data.get("fields", {}):
        raise HTTPException(404, f"field '{col}' not found")
    del data["fields"][col]

    # Clean orphaned tag_types: keep only ids referenced by remaining fields
    ref_ids: set[int] = set()
    for raw in data["fields"].values():
        if "source" in raw:
            _collect_toml_tag_ids(raw.get("source"), ref_ids)
            _collect_toml_tag_ids(raw.get("sources"), ref_ids)
        if "guard" in raw:
            for g in (raw["guard"] if isinstance(raw["guard"], list) else [raw["guard"]]):
                for entry in (g if isinstance(g, list) else [g]):
                    _collect_toml_tag_ids(entry, ref_ids)

    data["tag_types"] = {
        k: v for k, v in data.get("tag_types", {}).items()
        if int(k) in ref_ids
    }

    _schema_registry.save()
    return {"ok": True}


def _collect_toml_tag_ids(obj: Any, ids: set[int]) -> None:
    """Recursively collect tag IDs from TOML source/guard entries."""
    if obj is None:
        return
    if isinstance(obj, dict):
        sid = obj.get("id")
        if isinstance(sid, int):
            ids.add(sid)
        via = obj.get("via")
        if isinstance(via, list):
            for v in via:
                if isinstance(v, dict) and isinstance(v.get("tag"), int):
                    ids.add(v["tag"])
    elif isinstance(obj, list):
        for item in obj:
            _collect_toml_tag_ids(item, ids)


# ── Enum refs ──

@router.get("/enum-refs")
def get_enum_refs():
    """Return valid enum_ref options from tag_registry metadata."""
    tag_reg = _read_tag_registry()
    meta = tag_reg.get("metadata", {})
    refs = []
    for key, enum_class in meta.items():
        if key.startswith("s_"):
            refs.append({"variant": key, "enum_class": enum_class})
    refs.sort(key=lambda r: r["variant"])
    return {"enum_refs": refs}


# ── Autocomplete ──

@router.get("/sources/search")
def search_sources(q: str = Query("", description="Search prefix — name, alias, or ID")):
    """Search tag_registry + card_asset_registry for source autocomplete."""
    results: list[dict] = []
    q_lower = q.lower().strip()

    # Search tag_registry
    tag_reg = _read_tag_registry()
    tags_data = tag_reg.get("tags", {})
    meta = tag_reg.get("metadata", {})

    for tag_id, tag in tags_data.items():
        name = tag.get("name", "")
        game_tag = tag.get("game_tag_name", "")
        aliases = tag.get("aliases", [])
        tag_type = tag.get("type", "unknown")

        # Map type
        type_map = {
            "scalar": "number", "bool": "boolean", "enum": "enum",
            "bitfield": "bitfield", "card_id": "card_id", "deck_id": "deck_id",
            "subset_id": "subset_id", "tag_id": "tag_id", "entity_id": "id",
            "unknown": "number",
        }
        mapped_type = type_map.get(tag_type, "number")

        # Get enum_ref for enum/bitfield tags
        enum_ref = None
        if tag_type == "enum":
            enum_ref = tag.get("enum_ref", "")
        elif tag_type == "bitfield":
            enum_ref = tag.get("bit_enum", "")

        # Match
        if q_lower:
            match = q_lower in name.lower() or q_lower in game_tag.lower() or tag_id == q_lower
            if not match:
                for alias in aliases:
                    if q_lower in alias.lower():
                        match = True
                        break
            if not match:
                continue

        results.append({
            "src": "tag",
            "id": int(tag_id),
            "name": name or game_tag or f"tag_{tag_id}",
            "type": mapped_type,
            "enum_ref": enum_ref,
            "game_tag_name": game_tag,
        })

    # Search card_asset_registry
    card_reg = _read_card_asset_registry()
    card_fields = card_reg.get("fields", {})
    for field_name, field in card_fields.items():
        field_name_str = str(field_name)
        cname = field.get("name", "")
        ctype = field.get("type", "")
        caliases = field.get("aliases", [])

        # Map card type
        card_type_map = {"number": "number", "string": "string", "locale_string": "locale_text", "jsonb": "jsonb"}
        mapped_card_type = card_type_map.get(ctype, "string")

        if q_lower:
            match = q_lower in field_name_str.lower() or q_lower in cname.lower()
            if not match:
                for alias in caliases:
                    if q_lower in alias.lower():
                        match = True
                        break
            if not match:
                continue

        results.append({
            "src": "card",
            "id": None,
            "card_field": field_name_str,
            "name": cname or field_name_str,
            "type": mapped_card_type,
            "enum_ref": None,
        })

    # deduplicate and limit
    seen = set()
    unique = []
    for r in results:
        key = f"{r['src']}:{r.get('id')}:{r.get('card_field', '')}"
        if key not in seen:
            seen.add(key)
            unique.append(r)
            if len(unique) >= 30:
                break

    return {"results": unique}
