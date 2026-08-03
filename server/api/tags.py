"""Tag editor API — list, detail, update, reference, code-refs, cards."""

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
_CARD_IMAGES_DIR = paths.root() / "artifacts" / "card_images" / "current"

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
    from src.server.infra.tag_index import tag_index
    tag_index.reload()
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


# ── GET /api/tags/{id}/cards ─────────────────────────────────────────────────

@router.get("/tags/{tag_id}/cards")
def get_tag_cards(
    tag_id: int,
    value_filter: str = Query(""),
    scope: str = Query(""),
    version_id: int = Query(None, description="Specific version_id; defaults to latest"),
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    # Get tag info for enum name lookup
    
    tag = _tag_registry.data.get("tags", {}).get(str(tag_id))
    if tag is None:
        raise HTTPException(404, f"tag {tag_id} not found")

    tag_type = tag.get("type", "unknown")
    enum_name = tag.get("game_tag_name", "")
    meta = _tag_registry.data.get("metadata", {})
    enum_ref = tag.get("enum_ref", "")
    bit_enum = tag.get("bit_enum", "")

    conn = _get_pg()
    try:
        cur = conn.cursor()

        # Build WHERE from value_filter using parse_number_value
        where_parts = ["ct.tag_id = %s"]
        params: list[Any] = [tag_id]

        if value_filter:
            from src.server.search.parser import parse_number_value

            and_groups = [g.strip() for g in value_filter.split("&")]
            for group in and_groups:
                atoms = parse_number_value(group)
                if atoms is None:
                    continue
                sub_parts: list[str] = []
                for atom in atoms:
                    if atom["op"] == "in":
                        for v in atom["values"]:
                            if v is None:
                                sub_parts.append("ct.origin_value IS NULL")
                            else:
                                sub_parts.append("ct.origin_value = %s")
                                params.append(v)
                    elif atom["op"] == "gt":
                        sub_parts.append("ct.origin_value > %s")
                        params.append(atom["value"])
                    elif atom["op"] == "gte":
                        sub_parts.append("ct.origin_value >= %s")
                        params.append(atom["value"])
                    elif atom["op"] == "lt":
                        sub_parts.append("ct.origin_value < %s")
                        params.append(atom["value"])
                    elif atom["op"] == "lte":
                        sub_parts.append("ct.origin_value <= %s")
                        params.append(atom["value"])
                    elif atom["op"] == "between":
                        sub_parts.append("ct.origin_value BETWEEN %s AND %s")
                        params.append(atom["low"])
                        params.append(atom["high"])
                if sub_parts:
                    where_parts.append("(" + " OR ".join(sub_parts) + ")")

        # Scope filter
        if scope == "main":
            where_parts.append("NOT (ct.is_reference AND NOT ct.is_power_keyword)")
        elif scope == "ref":
            where_parts.append("ct.is_reference")

        # Resolve version_id to a constant for partition pruning
        if version_id is not None:
            vid = version_id
        else:
            cur.execute("SELECT MAX(id) FROM version")
            vid = cur.fetchone()[0]

        where_parts.insert(0, "ct.version_id = %s")
        params.insert(0, vid)
        where_clause = " AND ".join(where_parts)

        # ── Query cards (batch: card_tag → collect dbf_ids → bulk lookup) ──

        cur.execute(
            f"SELECT ct.dbf_id, ct.origin_value, ct.ref_value,"
            f" ct.is_power_keyword, ct.is_reference"
            f" FROM card_tag ct"
            f" WHERE {where_clause}"
            f" ORDER BY ct.dbf_id ASC"
            f" LIMIT %s OFFSET %s",
            params + [limit, offset],
        )
        tag_rows = cur.fetchall()
        dbf_ids = [r[0] for r in tag_rows]

        # Batch lookups for enrichment (avoids Nested Loop JOIN across 320 partitions)
        name_map: dict[int, tuple] = {}
        set_map: dict[int, int] = {}
        text_map: dict[int, tuple] = {}
        hp_map: dict[int, int] = {}

        if dbf_ids:
            cur.execute(
                "SELECT m_id, (m_name).\"zhCN\", m_noteminiguid FROM card_asset_data"
                " WHERE version_id = %s AND m_id = ANY(%s)",
                (vid, dbf_ids),
            )
            name_map = {row[0]: (row[1], row[2]) for row in cur.fetchall()}

            cur.execute(
                "SELECT dbf_id, set_id FROM card_set"
                " WHERE version_id = %s AND dbf_id = ANY(%s)",
                (vid, dbf_ids),
            )
            set_map = {row[0]: row[1] for row in cur.fetchall()}

            cur.execute(
                "SELECT dbf_id, (plain_text).\"zhCN\", (html_text).\"zhCN\""
                " FROM card_text WHERE version_id = %s AND dbf_id = ANY(%s)",
                (vid, dbf_ids),
            )
            text_map = {row[0]: (row[1], row[2]) for row in cur.fetchall()}

            cur.execute(
                "SELECT dbf_id, value FROM card_tag"
                " WHERE version_id = %s AND tag_id = 380 AND dbf_id = ANY(%s)",
                (vid, dbf_ids),
            )
            hp_map = {row[0]: row[1] for row in cur.fetchall()}

        cards: list[dict] = []
        for row in tag_rows:
            dbf = row[0]
            nm = name_map.get(dbf, (None, None))
            cards.append({
                "dbf_id": dbf,
                "value": row[1],
                "ref_value": row[2],
                "is_power_keyword": row[3],
                "is_reference": row[4],
                "name": nm[0],
                "guid": nm[1],
                "set_id": set_map.get(dbf),
                "text": text_map.get(dbf, (None,))[0],
                "html_text": text_map.get(dbf, (None, None))[1],
                "hero_power_dbf_id": hp_map.get(dbf),
            })

        # Value distribution for filter dropdown
        cur.execute(
            "SELECT ct.origin_value, COUNT(*)"
            " FROM card_tag ct"
            " WHERE ct.version_id = %s AND ct.tag_id = %s"
            " GROUP BY ct.origin_value"
            " ORDER BY COUNT(*) DESC"
            " LIMIT 50",
            (vid, tag_id),
        )
        value_dist = {str(row[0]): row[1] for row in cur.fetchall()}

        # Total from tag_registry when unfiltered (matches DB COUNT exactly);
        # fall back to COUNT query only when filters are active (result set is small).
        if value_filter or scope:
            cur.execute(
                f"SELECT COUNT(*) FROM card_tag ct WHERE {where_clause}",
                params,
            )
            total = cur.fetchone()[0]
        else:
            total = tag.get("card_count", 0)

        # Enrich value labels from tag_enum if available
        value_labels: dict[str, str] = {}
        label_variant = enum_ref if tag_type == "enum" else (bit_enum if tag_type == "bitfield" else "")
        if label_variant:
            try:
                cur.execute(
                    "SELECT value, (label).\"zhCN\" FROM tag_enum WHERE variant = %s",
                    (label_variant,),
                )
                if tag_type == "bitfield":
                    for row in cur.fetchall():
                        if row[0] > 0:
                            value_labels[str(1 << (row[0] - 1))] = row[1]
                else:
                    value_labels = {str(row[0]): row[1] for row in cur.fetchall()}
            except Exception:
                pass

        # Second pass: compute value_display + has_image per card
        for c in cards:
            tv = c["value"]
            if tag_type == "bitfield" and value_labels:
                names = []
                v = int(tv)
                orig = v
                for bit_str, label in value_labels.items():
                    bit = int(bit_str)
                    if bit != 0 and (v & bit) == bit:
                        names.append(label)
                        v &= ~bit
                if names:
                    c["value_display"] = " ".join(names) + f" [{orig}]"
                else:
                    c["value_display"] = f"[ {orig} ]"
            else:
                label = value_labels.get(str(tv))
                c["value_display"] = f"{label} [{tv}]" if label else f"[ {tv} ]"
            c["has_image"] = (_CARD_IMAGES_DIR / f"{c['dbf_id']}.webp").exists()
            c["has_hero_image"] = (_CARD_IMAGES_DIR / f"{c['dbf_id']}_hero.webp").exists()
            c["has_bgs_image"] = (_CARD_IMAGES_DIR / f"{c['dbf_id']}_bgs.webp").exists()
            hp_id = c.get("hero_power_dbf_id")
            c["hero_power_has_image"] = bool(hp_id and (_CARD_IMAGES_DIR / f"{hp_id}.webp").exists())

        return {
            "cards": cards,
            "total": total,
            "value_distribution": value_dist,
            "value_labels": value_labels,
        }

    finally:
        conn.close()


# ── GET /api/tags/{id}/version-counts ────────────────────────────────────────

@router.get("/tags/{tag_id}/version-counts")
def get_version_counts(tag_id: int):
    """Return card counts per version for the trend chart."""
    
    if str(tag_id) not in _tag_registry.data.get("tags", {}):
        raise HTTPException(404, f"tag {tag_id} not found")

    conn = _get_pg()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT v.version_name, ts.card_count, ts.non_zero_count,
                   ts.eq1_count, ts.distinct_count
            FROM tag_stats ts
            JOIN version v ON v.id = ts.version_id
            WHERE ts.tag_id = %s
            ORDER BY v.id
        """, (tag_id,))

        points = []
        for row in cur.fetchall():
            points.append({
                "version": row[0],
                "card_count": row[1],
                "non_zero_count": row[2],
                "eq1_count": row[3],
                "distinct_count": row[4],
            })

        return {"tag_id": tag_id, "points": points}

    finally:
        conn.close()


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
