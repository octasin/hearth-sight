"""Card asset registry editor API — read/update card_asset_registry.toml human-editable fields."""

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from .deps import require_auth

from src.server.infra.card_asset_registry import card_asset_registry

router = APIRouter(prefix="/api")


# ── GET /api/card-asset-registry ──

@router.get("/card-asset-registry")
def get_card_asset_registry():
    reg = card_asset_registry
    data = reg.data
    metadata = data.get("metadata", {})
    fields = data.get("fields", {})

    result: list[dict[str, Any]] = []
    for field_name, info in fields.items():
        result.append({
            "field_name": field_name,
            "order": info.get("order", 0),
            "type": info.get("type", ""),
            "name": info.get("name", ""),
            "aliases": info.get("aliases", []),
            "description": info.get("description", ""),
        })
    result.sort(key=lambda f: f["order"])
    return {"metadata": metadata, "fields": result, "total": len(result)}


# ── PATCH /api/card-asset-registry/{field_name} ──

@router.patch("/card-asset-registry/{field_name}", dependencies=[Depends(require_auth)])
async def patch_card_asset_registry(field_name: str, request: Request):
    try:
        body = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(400, "Invalid JSON body")

    reg = card_asset_registry
    fields = reg.data.get("fields")
    if not fields or field_name not in fields:
        raise HTTPException(404, f"Field '{field_name}' not found")

    field = fields[field_name]

    # ── Name / aliases 唯一性校验 + 安全写入 ──
    new_name = body.get("name", field.get("name", ""))
    new_aliases = body.get("aliases", field.get("aliases", []))

    conflict = reg.check_name(new_name, field_name)
    if conflict is not None:
        raise HTTPException(409, f"name '{new_name}' 已被 field '{conflict}' 使用")
    alias_conflicts = reg.check_aliases(new_aliases, field_name)
    if alias_conflicts:
        first = next(iter(alias_conflicts.items()))
        raise HTTPException(409, f"alias '{first[0]}' 已被 field '{first[1]}' 使用")

    if "name" in body:
        reg.set_name(field_name, body["name"])
    if "aliases" in body:
        reg.set_aliases(field_name, body["aliases"])
    if "description" in body:
        field["description"] = body["description"]

    reg.save()
    return {"ok": True, "field_name": field_name}
