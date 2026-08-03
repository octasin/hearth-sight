"""Card detail API — single card full data with tags, asset_data, set_info, version diff."""

import tomllib
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from ..deps import require_auth

from src.infra.paths import paths
from src.infra.pg import pool_connection
from src.server.api.text_diff import diff_html_text
from src.server.infra.game_tag import CardType
from src.server.infra.card_asset_registry import card_asset_registry as _card_asset_registry
from src.server.infra.set_registry import set_registry as _set_registry
from src.server.infra.tag_enum import tag_enum as _tag_enum
from src.server.infra.tag_registry import tag_registry as _tag_registry

from .record import CardRecord
from .cache import latest_cache
from .diff import CardDiff
from .history import build_history
from .display.stats import build_stats
from .display.identity import build_identity
from .display.card_info import build_card_info
from .display.bg_races import build_bg_races

router = APIRouter(prefix="/api")

_CARD_IMAGES_DIR = paths.root() / "artifacts" / "card_images" / "current"
_REGEN_QUEUE_PATH = paths.root() / "artifacts" / "card_images" / "regeneration_queue.toml"


def _resolve_label(tag_id: int, value: int) -> list | str | None:
    meta = _tag_registry.data.get("tags", {}).get(str(tag_id), {})
    tag_type = meta.get("type", "")
    variant = meta.get("enum_ref") or meta.get("bit_enum", "")
    if not variant:
        return None
    if tag_type == "bitfield":
        return _tag_enum.parse_bitfield(variant, value)
    return _tag_enum.get_label(variant, value)


@router.get("/cards/{dbf_id}")
def get_card_detail(dbf_id: int):
    tag_meta = _tag_registry.data.get("tags", {})
    card_fields = _card_asset_registry.data.get("fields", {})

    with pool_connection() as conn:
        cur = conn.cursor()

        cur.execute("SELECT MAX(id) FROM version")
        version_id = cur.fetchone()[0]
        if version_id is None:
            raise HTTPException(404, "No versions in database")

        card = CardRecord(dbf_id, version_id, conn=conn)

        # ── asset_data ──
        cur.execute(
            """SELECT column_name, udt_name
               FROM information_schema.columns
               WHERE table_name = 'card_asset_data'
                 AND column_name NOT IN ('version_id', 'm_id')""",
        )
        pg_cols = {row[0]: row[1] for row in cur.fetchall()}

        sorted_fields = sorted(card_fields.items(), key=lambda kv: kv[1].get("order", 999))
        ordered_cols = [
            (f.lower(), pg_cols[f.lower()])
            for f, fi in sorted_fields
            if fi.get("order", 0) >= 0 and f.lower() in pg_cols
        ]

        select_parts = [
            f'(cad."{c}")."zhCN" AS "{c}"' if col_type == "locale_text" else f'cad."{c}"'
            for c, col_type in ordered_cols
        ]
        cur.execute(
            f"""SELECT {', '.join(select_parts)}
                FROM card_asset_data cad
                WHERE cad.m_id = %s AND cad.version_id = %s""",
            (dbf_id, version_id),
        )
        raw_row = cur.fetchone()
        if raw_row is None:
            raise HTTPException(404, f"Card {dbf_id} not found in version {version_id}")

        asset_data = {ordered_cols[i][0]: raw_row[i] for i in range(len(ordered_cols))}
        guid = asset_data.get("m_noteminiguid", "")
        name = asset_data.get("m_name", "") or ""

        # ── Tags ──
        raw = card.raw_tags
        tags = []
        for tid, tag in raw.items():
            tid_str = str(tid)
            meta = tag_meta.get(tid_str, {})
            tag_type = meta.get("type", "unknown")
            tags.append({
                "id": tid,
                "value": tag.origin_value,
                "is_power_keyword": tag.is_power_keyword,
                "is_reference": tag.is_reference,
                "name": meta.get("game_tag_name", ""),
                "type": tag_type,
                "enum_ref": meta.get("enum_ref") or None,
                "bit_enum": meta.get("bit_enum") or None,
                "display_name": meta.get("name", ""),
                "value_label": _resolve_label(tid, tag.origin_value),
            })

        # ── Display layers ──
        stats = build_stats(card)
        identity = build_identity(card)
        card_info = build_card_info(card)
        bg_races = build_bg_races(card)

        # ── Pre-cache CardRecord lazy properties ──
        version_name = card.version_name
        first_seen = card.first_seen_version

        # ── Status vs previous version ──
        cur.execute("SELECT id FROM version ORDER BY id DESC LIMIT 2")
        versions = [v[0] for v in cur.fetchall()]
        status = "new"
        diff_tags: list[dict[str, Any]] = []

        if len(versions) >= 2 and version_id == versions[0]:
            prev_id = versions[1]
            cur.execute(
                "SELECT 1 FROM card_asset_data WHERE m_id = %s AND version_id = %s",
                (dbf_id, prev_id),
            )
            if cur.fetchone():
                cur.execute(
                    """SELECT tag_id, origin_value FROM card_tag
                       WHERE dbf_id = %s AND version_id = %s""",
                    (dbf_id, prev_id),
                )
                prev_tags = {row[0]: row[1] for row in cur.fetchall()}

                curr_tags = {tag["id"]: tag["value"] for tag in tags}
                if curr_tags != prev_tags:
                    status = "changed"
                    for tag in tags:
                        tid = tag["id"]
                        old_val = prev_tags.get(tid)
                        new_val = tag["value"]
                        if old_val != new_val:
                            diff_entry = {
                                "id": tid,
                                "name": tag["name"],
                                "old": old_val,
                                "new": new_val,
                            }
                            variant = tag.get("enum_ref") or tag.get("bit_enum")
                            if variant:
                                diff_entry["old_label"] = _tag_enum.get_label(variant, old_val) if old_val is not None else None
                                diff_entry["new_label"] = _tag_enum.get_label(variant, new_val)
                            diff_tags.append(diff_entry)
                else:
                    status = "unchanged"

        # ── Set info ──
        set_id = card.set_id
        set_info = None
        if set_id is not None:
            row = _set_registry.get(set_id)
            if row is not None:
                set_info = {
                    "is_wild": row["is_wild"],
                    "is_standard": row["is_standard"],
                    "enum_name": row.get("enum_name") or "",
                    "release_order": row.get("release_order") or 0,
                    "is_collectible": row.get("is_collectible") or False,
                    "is_expansion": row.get("is_expansion") or False,
                    "craftable_when_wild": row.get("craftable_when_wild") or False,
                    "set_filter_event": row.get("set_filter_event") or "",
                    "standard_event": row.get("standard_event") or "",
                    "name": _set_registry.name(set_id, "zhCN"),
                }

        # ── Card text ──
        ct = card.card_text
        card_text_resp = None
        if ct:
            card_text_resp = {
                "text_builder_type": ct["text_builder_type"],
                "text_builder_name": ct["text_builder_name"],
                "raw_text": ct["raw_text"].get("zhCN", ""),
                "html_text": ct["html_text"].get("zhCN", ""),
                "export_text": ct["export_text"].get("zhCN", ""),
                "plain_text": ct["plain_text"].get("zhCN", ""),
            }

        # ── Golden card text diff ──
        triple_tag = raw.get(1429)
        triple_dbf = triple_tag.origin_value if triple_tag else 0
        if triple_dbf and card_text_resp and card_text_resp.get("html_text"):
            cur.execute(
                """SELECT (html_text)."zhCN" FROM card_text
                   WHERE dbf_id = %s AND version_id = %s""",
                (triple_dbf, version_id),
            )
            golden_row = cur.fetchone()
            if golden_row and golden_row[0]:
                card_text_resp["html_text_golden_diff"] = diff_html_text(
                    card_text_resp["html_text"], golden_row[0]
                )

        # ── Hero power ──
        card_type_tag = raw.get(202)
        card_type_val = card_type_tag.origin_value if card_type_tag else 0
        hero_power_tag = raw.get(380)
        hero_power_id = hero_power_tag.origin_value if hero_power_tag else 0
        hero_power = None
        if card_type_val == CardType.HERO and hero_power_id:
            # name
            cur.execute(
                """SELECT (m_name)."zhCN" FROM card_asset_data
                   WHERE m_id = %s AND version_id = %s""",
                (hero_power_id, version_id),
            )
            hp_name_row = cur.fetchone()
            hp_name = hp_name_row[0] if hp_name_row and hp_name_row[0] else ""
            # cost
            cur.execute(
                """SELECT value FROM card_tag
                   WHERE dbf_id = %s AND version_id = %s AND tag_id = 48""",
                (hero_power_id, version_id),
            )
            hp_cost_row = cur.fetchone()
            hp_cost = hp_cost_row[0] if hp_cost_row else 0
            # html_text
            cur.execute(
                """SELECT (html_text)."zhCN" FROM card_text
                   WHERE dbf_id = %s AND version_id = %s""",
                (hero_power_id, version_id),
            )
            hp_text_row = cur.fetchone()
            hp_html = hp_text_row[0] if hp_text_row and hp_text_row[0] else ""
            if hp_name or hp_html:
                hero_power = {
                    "name": hp_name,
                    "cost": hp_cost,
                    "html_text": hp_html,
                }

        # ── Images ──
        has_image = (_CARD_IMAGES_DIR / f"{dbf_id}.webp").exists()
        has_hero_image = (_CARD_IMAGES_DIR / f"{dbf_id}_hero.webp").exists()
        has_bgs_image = (_CARD_IMAGES_DIR / f"{dbf_id}_bgs.webp").exists()

        return {
            "dbf_id": dbf_id,
            "guid": guid,
            "set_id": set_id,
            "name": name,
            "stats": stats,
            "identity": identity,
            "keywords": card.keywords,
            "card_info": card_info,
            "bg_races": bg_races,
            "tags": tags,
            "version_name": version_name,
            "first_seen_version": first_seen,
            "status": status,
            "diff_tags": diff_tags,
            "has_image": has_image,
            "has_hero_image": has_hero_image,
            "has_bgs_image": has_bgs_image,
            "asset_data": asset_data,
            "set_info": set_info,
            "card_text": card_text_resp,
            "hero_power": hero_power,
        }


@router.post("/cards/{dbf_id}/queue-regen", dependencies=[Depends(require_auth)])
def queue_regen(dbf_id: int):
    """Add card's dbf_id to the regeneration queue."""
    import tomli_w

    try:
        with open(_REGEN_QUEUE_PATH, "rb") as f:
            data = tomllib.load(f)
    except (FileNotFoundError, tomllib.TOMLDecodeError):
        data = {"ids": []}

    ids = set(data.get("ids", []))
    if dbf_id in ids:
        return {"status": "ok", "already_queued": True, "dbf_id": dbf_id}

    ids.add(dbf_id)
    data["ids"] = sorted(ids)

    _REGEN_QUEUE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(_REGEN_QUEUE_PATH, "wb") as f:
        tomli_w.dump(data, f)

    return {"status": "ok", "already_queued": False, "dbf_id": dbf_id}


@router.get("/cards/{dbf_id}/versions")
def get_card_versions(dbf_id: int):
    """List all game versions where this card exists (descending)."""
    with pool_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT v.id, v.version_name
               FROM card_asset_data cad
               JOIN version v ON v.id = cad.version_id
               WHERE cad.m_id = %s
               ORDER BY v.id DESC""",
            (dbf_id,),
        )
        rows = cur.fetchall()

    if not rows:
        raise HTTPException(404, f"Card {dbf_id} not found in any version")

    return {
        "dbf_id": dbf_id,
        "versions": [{"version_id": r[0], "version_name": r[1]} for r in rows],
    }


@router.get("/cards/{dbf_id}/diff")
def get_card_diff(
    dbf_id: int,
    from_: int = Query(alias="from"),
    to: int = Query(),
):
    """Diff two versions of the same card.

    *from* is the baseline (older), *to* is the target (newer).
    Values in the response are ``old_value`` (from) → ``new_value`` (to).
    """
    cur_version = _query_version_id()
    if cur_version is None:
        raise HTTPException(404, "No versions in database")

    left = latest_cache.get(dbf_id) if to == cur_version else _make_record(dbf_id, to)
    right = latest_cache.get(dbf_id) if from_ == cur_version else _make_record(dbf_id, from_)

    # 404 only if the card exists in neither version
    if not left.asset and not right.asset:
        raise HTTPException(404, f"Card {dbf_id} not found in version {from_} or {to}")

    diff = CardDiff(left, right)

    return {
        "dbf_id": dbf_id,
        "from": {"version_id": from_, "version_name": right.version_name},
        "to": {"version_id": to, "version_name": left.version_name},
        "tags": diff.tags,
        "asset": diff.asset,
        "text": diff.text,
        "set": diff.set,
        "has_changes": diff.has_changes,
    }


@router.get("/cards/{dbf_id}/history")
def get_card_history(dbf_id: int):
    """Full version history — diffs of every adjacent version pair with changes.

    Only version pairs where at least one section (tags / asset / text / set)
    changed are included.  Each section contains only the entries that differ.
    """
    with pool_connection() as conn:
        return build_history(dbf_id, conn)


def _make_record(dbf_id: int, version_id: int) -> CardRecord:
    """Create a fully-eager-loaded CardRecord using a pooled connection."""
    from src.infra.pg import _pool

    conn = _pool.getconn()
    try:
        record = CardRecord(dbf_id, version_id, conn=conn)
        # Eager-load everything CardDiff and the response need
        record.raw_tags
        record.asset
        record.card_text
        record.set_id
        record.version_name
        record.first_seen_version
        record._conn = None  # detach — all data cached
        return record
    finally:
        _pool.putconn(conn)


def _query_version_id() -> int | None:
    with pool_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT MAX(id) FROM version")
        row = cur.fetchone()
        return row[0] if row else None
