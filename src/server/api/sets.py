"""Set editor API — list, update, card preview."""

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from .deps import require_auth

from src.infra.paths import paths
from src.infra.pg import connect
from src.server.infra.set_registry import set_registry as _sr

router = APIRouter(prefix="/api")

_ARTIFACTS_DIR = paths.root() / "artifacts"


# ── GET /api/sets — list ──────────────────────────────────────────────────────

@router.get("/sets")
def list_sets(
    search: str = Query(""),
    sort: str = Query("id"),
    order: str = Query("asc"),
):
    rows: list[dict[str, Any]] = []
    for s in _sr.all():
        name = _sr.name(s["set_id"], "zhCN") or s.get("enum_name", "") or ""
        if search and search.lower() not in name.lower():
            continue
        rows.append({
            "id": s["set_id"],
            "name": name,
            "enum_name": s.get("enum_name") or "",
            "is_wild": s["is_wild"],
            "is_standard": s["is_standard"],
            "release_order": s.get("release_order") or 0,
            "is_collectible": s.get("is_collectible") or False,
        })

    reverse = order == "desc"
    if sort == "name":
        rows.sort(key=lambda row: row["name"].lower(), reverse=reverse)
    elif sort == "enum_name":
        rows.sort(key=lambda row: row["enum_name"].lower() if row["enum_name"] else "", reverse=reverse)
    elif sort == "is_wild":
        rows.sort(key=lambda row: row["is_wild"], reverse=reverse)
    elif sort == "is_standard":
        rows.sort(key=lambda row: row["is_standard"], reverse=reverse)
    else:
        rows.sort(key=lambda row: row["id"], reverse=reverse)

    conn = connect()
    try:
        card_counts = _get_card_counts(conn)
    finally:
        conn.close()
    for r in rows:
        r["card_count"] = card_counts.get(r["id"], 0)

    return {"sets": rows, "total": len(rows)}


def _get_card_counts(conn) -> dict[int, int]:
    cur = conn.cursor()
    cur.execute("SELECT MAX(id) FROM version")
    vid = cur.fetchone()[0]
    cur.execute(
        "SELECT cs.set_id, COUNT(*)"
        " FROM card_set cs"
        " WHERE cs.version_id = %s"
        " GROUP BY cs.set_id",
        (vid,),
    )
    return {row[0]: row[1] for row in cur.fetchall()}


# ── GET /api/sets/{id}/cards — preview ────────────────────────────────────────

@router.get("/sets/{set_id}/cards")
def get_set_cards(set_id: int):
    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute("SELECT MAX(id) FROM version")
        version_id = cur.fetchone()[0]

        cur.execute("""
            SELECT cad.m_id, (cad.m_name ->> 'zhCN')
            FROM card_asset_data cad
            JOIN card_set cs ON cs.dbf_id = cad.m_id AND cs.version_id = cad.version_id
            WHERE cad.version_id = %s AND cs.set_id = %s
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
            SELECT COUNT(*) FROM card_asset_data cad
            JOIN card_set cs ON cs.dbf_id = cad.m_id AND cs.version_id = cad.version_id
            WHERE cad.version_id = %s AND cs.set_id = %s
        """, (version_id, set_id))
        total = cur.fetchone()[0]

        return {"cards": cards, "total": total}
    finally:
        conn.close()


# ── PATCH /api/sets/{id} ────────────────────────────────────────────────────

@router.patch("/sets/{set_id}", dependencies=[Depends(require_auth)])
async def update_set(set_id: int, request: Request):
    try:
        body = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(400, "Invalid JSON body")

    if "is_wild" in body and isinstance(body["is_wild"], bool):
        try:
            _sr.set_wild(set_id, body["is_wild"])
        except KeyError:
            raise HTTPException(404, f"set {set_id} not found")
    if "is_standard" in body and isinstance(body["is_standard"], bool):
        try:
            _sr.set_standard(set_id, body["is_standard"])
        except KeyError:
            raise HTTPException(404, f"set {set_id} not found")

    return {"ok": True}
