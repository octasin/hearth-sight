"""Tag editor API — list, detail, update, reference, code-refs. 卡牌列表已拆至 tag_cards.py."""

import json
import os
import re
import tomllib
from pathlib import Path
from typing import Any

import psycopg2
from fastapi import APIRouter, Depends, HTTPException, Query, Request

from .deps import require_auth

from src.infra.paths import paths
from src.infra.pg import connect
from src.server.infra.tag_registry import tag_registry as _tag_registry

router = APIRouter(prefix="/api")

# ── Paths ─────────────────────────────────────────────────────────────────────

_KNOWLEDGE_DIR = paths.root() / "knowledge" / "notes" / "tags" / "by_id"
_CODE_REFS_PATH = paths.root() / "artifacts" / "tag_code_refs.toml"

# ── Constants ─────────────────────────────────────────────────────────────────

VALID_STATUSES = {"new", "pending", "done", "review", "retired"}
VALID_TYPES = {"unknown", "scalar", "bool", "enum", "bitfield", "card_id", "deck_id", "subset_id", "tag_id", "entity_id", "ignored"}
TYPE_EXTRA_MAP = {"enum": "enum_ref", "bitfield": "bit_enum", "bool": "bool_kind"}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_pg() -> Any:
    return connect()


# ── GET /api/tags — list ──────────────────────────────────────────────────────

@router.get("/tags")
def list_tags(
    search: str = Query(""),
    status: list[str] = Query([]),
    type: list[str] = Query([], alias="type"),
    sort: str = Query("id"),
    order: str = Query("asc"),
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    near_id: int = Query(None),
    hide_zero: bool = Query(False),
):
    tags_data = _tag_registry.data.get("tags", {})

    # Collect all tags
    rows: list[dict] = []
    for tag_id, tag in tags_data.items():
        rows.append({
            "id": int(tag_id),
            "game_tag_name": tag.get("game_tag_name", ""),
            "name": tag.get("name", ""),
            "type": tag.get("type", "unknown"),
            "status": tag.get("status", "new"),
            "card_count": tag.get("card_count", 0),
        })

    # Filter: status
    if status:
        status_set = set(status)
        rows = [r for r in rows if r["status"] in status_set]

    # Filter: type
    if type:
        type_set = set(type)
        rows = [r for r in rows if r["type"] in type_set]

    # Filter: hide zero card_count
    if hide_zero:
        rows = [r for r in rows if r["card_count"] > 0]

    # Filter: search
    if search:
        q = search.lower()
        rows = [
            r for r in rows
            if q in str(r["id"])
            or q in r["name"].lower()
            or q in r["game_tag_name"].lower()
        ]

    # Sort
    reverse = order == "desc"
    sort_key = sort if sort in ("id", "name", "game_tag_name", "type", "status", "card_count") else "id"
    if sort_key in ("id", "card_count"):
        rows.sort(key=lambda r: r[sort_key] or 0, reverse=reverse)
    else:
        rows.sort(key=lambda r: str(r.get(sort_key, "")).lower(), reverse=reverse)

    total = len(rows)

    # If near_id provided, find the page containing that tag
    if near_id is not None:
        for i, r in enumerate(rows):
            if r["id"] == near_id:
                page = (i // per_page) + 1
                break

    # Paginate
    start = (page - 1) * per_page
    end = start + per_page
    page_rows = rows[start:end]

    return {"tags": page_rows, "total": total, "page": page, "per_page": per_page}


# ── GET /api/tags/{id} ──────────────────────────────────────────────────────

@router.get("/tags/{tag_id}")
def get_tag(tag_id: int):
    tags_data = _tag_registry.data.get("tags", {})
    key = str(tag_id)
    if key not in tags_data:
        raise HTTPException(404, f"tag {tag_id} not found")

    tag = dict(tags_data[key])
    tag["id"] = tag_id

    # Check reference exists
    tag["has_reference"] = _find_reference_file(tag_id) is not None

    # Get metadata for enum_ref/bit_enum dropdowns
    meta = _tag_registry.data.get("metadata", {})
    enum_keys = [k for k in meta if k.startswith("s_")]
    tag["_meta_enum_keys"] = enum_keys

    return tag


# ── PATCH /api/tags/{id} ──────────────────────────────────────────────────────

@router.patch("/tags/{tag_id}", dependencies=[Depends(require_auth)])
async def update_tag(tag_id: int, request: Request):
    body = await request.json()
    reg = _tag_registry
    tags_data = reg.data.get("tags", {})
    key = str(tag_id)
    if key not in tags_data:
        raise HTTPException(404, f"tag {tag_id} not found")

    tag = tags_data[key]

    # Validate type
    new_type = body.get("type", tag.get("type", "unknown"))
    if new_type not in VALID_TYPES:
        raise HTTPException(400, f"invalid type: {new_type}")

    # Validate type-linked fields
    meta = reg.data.get("metadata", {})
    enum_keys = [k for k in meta if k.startswith("s_")]
    extra_field = TYPE_EXTRA_MAP.get(new_type)
    if extra_field and extra_field in ("enum_ref", "bit_enum"):
        extra_val = body.get(extra_field)
        if extra_val and extra_val not in enum_keys:
            raise HTTPException(400, f"{extra_field} '{extra_val}' not in metadata")

    # Apply human-editable fields
    # ── Name / aliases 唯一性校验 + 安全写入 ──
    new_name = body.get("name", tag.get("name", ""))
    new_aliases = body.get("aliases", tag.get("aliases", []))

    conflict = _tag_registry.check_name(new_name, tag_id)
    if conflict is not None:
        raise HTTPException(409, f"name '{new_name}' 已被 tag {conflict} 使用")
    alias_conflicts = _tag_registry.check_aliases(new_aliases, tag_id)
    if alias_conflicts:
        first = next(iter(alias_conflicts.items()))
        raise HTTPException(409, f"alias '{first[0]}' 已被 tag {first[1]} 使用")

    if "name" in body:
        _tag_registry.set_name(tag_id, body["name"])
    if "aliases" in body:
        _tag_registry.set_aliases(tag_id, body["aliases"])

    for field in ("type", "enum_ref", "bit_enum", "bool_kind", "description"):
        if field in body:
            tag[field] = body[field]

    # Type change → clear stale extra fields
    for extra, ref_field in TYPE_EXTRA_MAP.items():
        if extra != new_type:
            tag.pop(ref_field, None)

    reg.save()
    reg.reload()
    return {"ok": True}


# ── GET /api/tags/{id}/value-labels — lightweight, for frontend recompute ──────

@router.get("/tags/{tag_id}/value-labels")
def get_value_labels(tag_id: int):
    """Return enum labels for the tag's current type/enum_ref/bit_enum."""
    
    tag = _tag_registry.data.get("tags", {}).get(str(tag_id))
    if tag is None:
        raise HTTPException(404, f"tag {tag_id} not found")

    tag_type = tag.get("type", "unknown")
    labels: dict[str, str] = {}

    if tag_type == "enum":
        enum_ref = tag.get("enum_ref", "")
    elif tag_type == "bitfield":
        enum_ref = tag.get("bit_enum", "")
    else:
        enum_ref = ""

    if enum_ref:
        conn = _get_pg()
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT value, (label).\"zhCN\" FROM tag_enum WHERE variant = %s",
                (enum_ref,),
            )
            if tag_type == "bitfield":
                for row in cur.fetchall():
                    if row[0] > 0:
                        labels[str(1 << (row[0] - 1))] = row[1]
            else:
                labels = {str(row[0]): row[1] for row in cur.fetchall()}
        finally:
            conn.close()

    return {"tag_type": tag_type, "labels": labels}


# ── GET /api/tags/{id}/reference ─────────────────────────────────────────────

_REF_PATTERN = re.compile(r"^tag(\d+)(?:_|\.)")

def _find_reference_file(tag_id: int) -> Path | None:
    """Find knowledge note for tag_id.

    Matches: tag008.md, tag017_PLAYSTATE.md, 1427.md.
    """
    for f in _KNOWLEDGE_DIR.iterdir():
        if not f.is_file() or f.suffix != ".md":
            continue
        m = _REF_PATTERN.match(f.name)
        if m and int(m.group(1)) == tag_id:
            return f
    plain = _KNOWLEDGE_DIR / f"{tag_id}.md"
    if plain.exists():
        return plain
    return None


@router.get("/tags/{tag_id}/reference")
def get_reference(tag_id: int):
    ref_file = _find_reference_file(tag_id)
    if ref_file is None:
        return {"found": False}
    content = ref_file.read_text(encoding="utf-8")
    return {"found": True, "content": content, "filename": ref_file.name}


# ── GET /api/tags/{id}/code-refs ─────────────────────────────────────────────

def _load_code_refs() -> dict:
    """Load tag_code_refs.toml. Returns empty dict if file doesn't exist."""
    if not _CODE_REFS_PATH.exists():
        return {}
    with open(_CODE_REFS_PATH, "rb") as f:
        return tomllib.load(f)


@router.get("/tags/{tag_id}/code-refs")
def get_code_refs(tag_id: int):
    
    if str(tag_id) not in _tag_registry.data.get("tags", {}):
        raise HTTPException(404, f"tag {tag_id} not found")

    refs = _load_code_refs()
    sections = refs.get(str(tag_id), {}).get("sections", [])

    # Read code from source files on demand
    full_cs_dir = _CODE_REFS_PATH.parent / "full_cs"
    enriched: list[dict] = []
    for s in sections:
        file = s.get("file", "")
        snippet_start = s.get("snippet_start", 1)
        snippet_end = s.get("snippet_end", snippet_start)
        code = ""
        fpath = full_cs_dir / file
        if fpath.exists():
            try:
                all_lines = fpath.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
                code = "".join(all_lines[snippet_start - 1 : snippet_end])
            except Exception:
                pass
        enriched.append({
            "file": file,
            "lines": s.get("lines", []),
            "snippet_start": snippet_start,
            "snippet_end": snippet_end,
            "title": s.get("title", ""),
            "code": code,
        })

    return {"sections": enriched}


# ── GET /api/versions ──────────────────────────────────────────────────────


@router.get("/versions")
def list_versions():
    """Return all known game versions sorted by id DESC."""
    conn = _get_pg()
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, version_name FROM version ORDER BY id DESC")
        versions = [{"id": row[0], "name": row[1]} for row in cur.fetchall()]
        return {"versions": versions, "total": len(versions)}
    finally:
        conn.close()

# ── 卡牌 & 版本趋势 API — 见 tag_cards.py ──

# ── GET /api/version-stats ──────────────────────────────────────────────────

@router.get("/version-stats")
def get_version_stats():
    """Return total card count per version for the trend chart reference line."""
    conn = _get_pg()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT v.version_name, vs.card_count
            FROM version_stats vs
            JOIN version v ON v.id = vs.version_id
            ORDER BY v.id
        """)

        points = []
        for row in cur.fetchall():
            points.append({
                "version": row[0],
                "card_count": row[1],
            })

        return {"points": points}

    finally:
        conn.close()
