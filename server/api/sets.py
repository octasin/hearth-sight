"""Set editor API — list, update, card preview. Backed by PG set_registry table."""

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request

from src.infra.pg import connect

router = APIRouter(prefix="/api")

_ARTIFACTS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "artifacts"


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_pg() -> Any:
    return connect()


def _load_set_names(conn) -> dict[int, str]:
    """Resolve set display names from tag_enum s_cardSetNames."""
    cur = conn.cursor()
    cur.execute("""
        SELECT value, (label)."zhCN" AS label
        FROM tag_enum WHERE variant = 's_cardSetNames'
    """)
    return {row[0]: row[1] for row in cur.fetchall() if row[1]}


# ── GET /api/sets — list ──────────────────────────────────────────────────────

@router.get("/sets")
def list_sets(
    search: str = Query(""),
    sort: str = Query("id"),
    order: str = Query("asc"),
):
    conn = _get_pg()
    try:
        set_names = _load_set_names(conn)
        cur = conn.cursor()
        cur.execute("""
            SELECT sr.set_id, sr.is_wild, sr.is_standard, sr.enum_name,
                   sr.release_order, sr.is_collectible
            FROM set_registry sr
            ORDER BY sr.set_id
        """)
        rows = []
        for row in cur.fetchall():
            sid = row[0]
            name = set_names.get(sid) or row[3] or f"Set {sid}"
            if search and search.lower() not in name.lower():
                continue
            rows.append({
                "id": sid,
                "name": name,
                "enum_name": row[3] or "",
                "is_wild": row[1],
                "is_standard": row[2],
                "release_order": row[4] or 0,
                "is_collectible": row[5] or False,
            })

        # Sort
        reverse = order == "desc"
        if sort == "name":
            rows.sort(key=lambda r: r["name"].lower(), reverse=reverse)
        elif sort == "enum_name":
            rows.sort(key=lambda r: r["enum_name"].lower() if r["enum_name"] else "", reverse=reverse)
        elif sort == "is_wild":
            rows.sort(key=lambda r: r["is_wild"], reverse=reverse)
        elif sort == "is_standard":
            rows.sort(key=lambda r: r["is_standard"], reverse=reverse)
        else:
            rows.sort(key=lambda r: r["id"], reverse=reverse)

        # Enrich with card_count
        card_counts = _get_card_counts(conn)
        for r in rows:
            r["card_count"] = card_counts.get(r["id"], 0)

        return {"sets": rows, "total": len(rows)}
    finally:
        conn.close()


def _get_card_counts(conn) -> dict[int, int]:
    cur = conn.cursor()
    cur.execute("""
        SELECT cad.set_id, COUNT(*)
        FROM card_asset_data cad
        WHERE cad.version_id = (SELECT MAX(id) FROM version)
          AND cad.set_id IS NOT NULL
        GROUP BY cad.set_id
    """)
    return {row[0]: row[1] for row in cur.fetchall()}


# ── GET /api/sets/{id}/cards — preview ────────────────────────────────────────

@router.get("/sets/{set_id}/cards")
def get_set_cards(set_id: int):
    conn = _get_pg()
    try:
        cur = conn.cursor()
        cur.execute("SELECT MAX(id) FROM version")
        version_id = cur.fetchone()[0]

        cur.execute("""
            SELECT cad.m_id, (cad.m_name)."zhCN"
            FROM card_asset_data cad
            WHERE cad.version_id = %s AND cad.set_id = %s
            ORDER BY cad.m_id
            LIMIT 10
        """, (version_id, set_id))

        cards = []
        for row in cur.fetchall():
            dbf_id = row[0]
            name = row[1]
            has_image = (_ARTIFACTS_DIR / "card_images" / "current" / f"{dbf_id}.webp").exists()
            cards.append({
                "dbf_id": dbf_id,
                "name": name or f"?#{dbf_id}",
                "has_image": has_image,
            })

        cur.execute("""
            SELECT COUNT(*) FROM card_asset_data
            WHERE version_id = %s AND set_id = %s
        """, (version_id, set_id))
        total = cur.fetchone()[0]

        return {"cards": cards, "total": total}
    finally:
        conn.close()


# ── PATCH /api/sets/{id} ────────────────────────────────────────────────────

@router.patch("/sets/{set_id}")
async def update_set(set_id: int, request: Request):
    try:
        body = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(400, "Invalid JSON body")

    fields = []
    params = []
    for field in ("is_wild", "is_standard"):
        if field in body and isinstance(body[field], bool):
            fields.append(f"{field} = %s")
            params.append(body[field])

    if not fields:
        return {"ok": True}

    params.append(set_id)
    conn = _get_pg()
    try:
        cur = conn.cursor()
        cur.execute(f"UPDATE set_registry SET {', '.join(fields)} WHERE set_id = %s", params)
        if cur.rowcount == 0:
            raise HTTPException(404, f"set {set_id} not found")
        conn.commit()
    finally:
        conn.close()

    return {"ok": True}
