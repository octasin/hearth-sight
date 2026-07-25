"""Card detail API — single card full data with tags, asset_data, set_info, version diff."""

import tomllib
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

from ...infra.builder_type_registry import get_builder_type_names
from ...infra.enum_extractor import enum_extractor
from ...infra.pg import connect

router = APIRouter(prefix="/api")

_TAG_REGISTRY_PATH = Path(__file__).resolve().parent.parent.parent.parent / "config" / "tag_registry.toml"
_CARD_REGISTRY_PATH = Path(__file__).resolve().parent.parent.parent.parent / "config" / "card_registry.toml"
_CARD_IMAGES_DIR = Path(__file__).resolve().parent.parent.parent.parent / "artifacts" / "card_images" / "current"
_REGEN_QUEUE_PATH = Path(__file__).resolve().parent.parent.parent.parent / "artifacts" / "card_images" / "regeneration_queue.toml"

# Well-known tag IDs for stats extraction
_STAT_TAG_IDS = {
    48: "cost",
    47: "atk",
    45: "health",
    54: "durability",
    292: "armor",
    1441: "tech_level",
}

# Tag IDs for identity section
_IDENTITY_TAG_IDS = {
    199: "class",
    202: "card_type",
    203: "rarity",
    200: "race",
    121: "spell_school",
    321: "collectible",
}


def _load_tag_registry() -> dict[str, Any]:
    with open(_TAG_REGISTRY_PATH, "rb") as f:
        return tomllib.load(f)


def _load_card_registry() -> dict[str, Any]:
    with open(_CARD_REGISTRY_PATH, "rb") as f:
        return tomllib.load(f)


def _get_pg() -> Any:
    return connect()


@router.get("/cards/{dbf_id}")
def get_card_detail(dbf_id: int):
    tag_registry = _load_tag_registry()
    tag_meta = tag_registry.get("tags", {})
    card_registry = _load_card_registry()
    card_fields = card_registry.get("fields", {})

    conn = _get_pg()
    try:
        cur = conn.cursor()

        # ── Latest version ──
        cur.execute("SELECT MAX(id) FROM version")
        version_id = cur.fetchone()[0]
        if version_id is None:
            raise HTTPException(404, "No versions in database")

        # ── card_asset_data (column discovery + TOML display order) ──
        cur.execute(
            """SELECT column_name, udt_name
               FROM information_schema.columns
               WHERE table_name = 'card_asset_data'
                 AND column_name NOT IN ('version_id', 'm_id')""",
        )
        pg_cols = {row[0]: row[1] for row in cur.fetchall()}

        # Order columns by card_registry.toml `order` field
        sorted_fields = sorted(card_fields.items(), key=lambda kv: kv[1].get("order", 999))
        ordered_cols = []
        for field_name, field_info in sorted_fields:
            storage = field_info.get("storage", "")
            if not storage.startswith("card_asset_data."):
                continue
            pg_col = storage.split(".", 1)[1]  # e.g. "m_name"
            if pg_col in pg_cols:
                ordered_cols.append((pg_col, pg_cols[pg_col]))

        select_parts = []
        for col_name, col_type in ordered_cols:
            if col_type == "locale_text":
                select_parts.append(f'(cad."{col_name}")."zhCN" AS "{col_name}"')
            else:
                select_parts.append(f'cad."{col_name}"')

        cur.execute(
            f"""SELECT {', '.join(select_parts)}
                FROM card_asset_data cad
                WHERE cad.m_id = %s AND cad.version_id = %s""",
            (dbf_id, version_id),
        )
        raw_row = cur.fetchone()
        if raw_row is None:
            raise HTTPException(404, f"Card {dbf_id} not found in version {version_id}")

        asset_data = {}
        for i in range(len(ordered_cols)):
            asset_data[ordered_cols[i][0]] = raw_row[i]
        card_dbf_id = dbf_id
        guid = asset_data.get("m_noteminiguid", "")
        name = asset_data.get("m_name", "") or ""

        # set_id is not in card_registry.toml — query it separately
        cur.execute(
            "SELECT set_id FROM card_asset_data WHERE m_id = %s AND version_id = %s",
            (dbf_id, version_id),
        )
        set_row = cur.fetchone()
        set_id = set_row[0] if set_row else None

        # ── Tags ──
        cur.execute(
            """SELECT tag_id, origin_value, is_power_keyword, is_reference
               FROM card_tag
               WHERE dbf_id = %s AND version_id = %s
               ORDER BY tag_id""",
            (dbf_id, version_id),
        )

        tags = []
        stats: dict[str, int | None] = {}
        identity: dict[str, dict[str, Any]] = {}

        for tag_row in cur.fetchall():
            tag_id = tag_row[0]
            tag_value = tag_row[1]
            is_pk = tag_row[2]
            is_ref = tag_row[3]
            tid_str = str(tag_id)

            meta = tag_meta.get(tid_str, {})
            tag_name = meta.get("game_tag_name", "")
            tag_type = meta.get("type", "unknown")
            enum_ref = meta.get("enum_ref", "")
            bit_enum = meta.get("bit_enum", "")

            entry: dict[str, Any] = {
                "id": tag_id,
                "value": tag_value,
                "is_power_keyword": is_pk,
                "is_reference": is_ref,
                "name": tag_name,
                "type": tag_type,
                "enum_ref": enum_ref or None,
                "bit_enum": bit_enum or None,
                "display_name": meta.get("name", ""),
            }
            tags.append(entry)

            # Extract stats
            if tag_id in _STAT_TAG_IDS:
                stats[_STAT_TAG_IDS[tag_id]] = tag_value

            # Collect identity
            if tag_id in _IDENTITY_TAG_IDS:
                identity[_IDENTITY_TAG_IDS[tag_id]] = {
                    "value": tag_value,
                    "enum_ref": enum_ref or bit_enum,
                    "type": tag_type,
                }

        # ── Version name ──
        cur.execute("SELECT version_name FROM version WHERE id = %s", (version_id,))
        vrow = cur.fetchone()
        version_name = vrow[0] if vrow else ""

        # ── First seen version ──
        cur.execute(
            """SELECT v.version_name FROM card_asset_data ca
               JOIN version v ON v.id = ca.version_id
               WHERE ca.m_id = %s
               ORDER BY ca.version_id ASC LIMIT 1""",
            (dbf_id,),
        )
        fsv = cur.fetchone()
        first_seen = fsv[0] if fsv else ""

        # ── Enrich tags with enum labels ──
        # Collect unique variants to batch-load enum labels
        variants: set[str] = set()
        for t in tags:
            ref = t.get("enum_ref") or t.get("bit_enum")
            if ref:
                variants.add(ref)

        enum_labels: dict[str, dict[int, str]] = {}
        for variant in variants:
            cur.execute(
                """SELECT value, (label)."zhCN"
                   FROM tag_enum WHERE variant = %s""",
                (variant,),
            )
            enum_labels[variant] = {row[0]: row[1] for row in cur.fetchall()}

        for t in tags:
            variant = t.get("enum_ref") or t.get("bit_enum")
            if variant and variant in enum_labels:
                labels = enum_labels[variant]
                if t["type"] == "bitfield":
                    bits = []
                    v = int(t["value"])
                    for enum_val, label in sorted(labels.items()):
                        if enum_val <= 0:
                            continue
                        bit_val = 1 << (enum_val - 1)
                        if (v & bit_val) == bit_val:
                            bits.append({"label": label, "bit": bit_val})
                            v &= ~bit_val
                    if v:
                        bits.append({"label": None, "bit": v})
                    t["value_label"] = bits if bits else None
                else:
                    t["value_label"] = labels.get(t["value"])
            else:
                t["value_label"] = None

        # Enrich identity labels
        for key, id_info in identity.items():
            variant = id_info.get("enum_ref")
            if variant and variant in enum_labels:
                labels = enum_labels[variant]
                if id_info["type"] == "bitfield":
                    bits = []
                    v = int(id_info["value"])
                    for enum_val, label in sorted(labels.items()):
                        if enum_val <= 0:
                            continue
                        bit_val = 1 << (enum_val - 1)
                        if (v & bit_val) == bit_val:
                            bits.append({"label": label, "bit": bit_val})
                            v &= ~bit_val
                    id_info["label"] = bits
                else:
                    id_info["label"] = labels.get(id_info["value"])
            else:
                id_info["label"] = None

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
                # Compare tags
                cur.execute(
                    """SELECT tag_id, origin_value, is_power_keyword, is_reference FROM card_tag
                       WHERE dbf_id = %s AND version_id = %s""",
                    (dbf_id, prev_id),
                )
                prev_tags = {row[0]: row[1] for row in cur.fetchall()}

                curr_tags = {t["id"]: t["value"] for t in tags}
                if curr_tags != prev_tags:
                    status = "changed"
                    # Build diff for changed tags
                    for t in tags:
                        tid = t["id"]
                        old_val = prev_tags.get(tid)
                        new_val = t["value"]
                        if old_val != new_val:
                            diff_entry = {
                                "id": tid,
                                "name": t["name"],
                                "old": old_val,
                                "new": new_val if old_val is None or new_val != old_val else None,
                            }
                            # Enrich with labels
                            variant = t.get("enum_ref") or t.get("bit_enum")
                            if variant and variant in enum_labels:
                                labels = enum_labels[variant]
                                diff_entry["old_label"] = labels.get(old_val) if old_val is not None else None
                                diff_entry["new_label"] = labels.get(new_val)
                            diff_tags.append(diff_entry)
                else:
                    status = "unchanged"

        # ── Card text ──
        cur.execute(
            """SELECT text_builder_type,
                      (raw_text)."zhCN",
                      (html_text)."zhCN",
                      (export_text)."zhCN",
                      (plain_text)."zhCN"
               FROM card_text
               WHERE dbf_id = %s AND version_id = %s""",
            (dbf_id, version_id),
        )
        text_row = cur.fetchone()
        _btype_names = get_builder_type_names()
        builder_name = ""
        if not enum_extractor.is_error(_btype_names):
            builder_name = _btype_names.get(text_row[0], "") if text_row else ""

        card_text = None
        if text_row:
            card_text = {
                "text_builder_type": text_row[0],
                "text_builder_name": builder_name,
                "raw_text": text_row[1],
                "html_text": text_row[2],
                "export_text": text_row[3],
                "plain_text": text_row[4],
            }

        # ── Set info ──
        set_info = None
        if set_id is not None:
            cur.execute(
                """SELECT sr.is_wild, sr.is_standard, sr.enum_name,
                          sr.release_order, sr.is_collectible, sr.is_expansion,
                          sr.craftable_when_wild, sr.set_filter_event,
                          sr.standard_event,
                          (te.label)."zhCN" AS name
                   FROM set_registry sr
                   LEFT JOIN tag_enum te
                     ON te.value = sr.set_id
                    AND te.enum_class = 'TAG_CARD_SET'
                    AND te.variant = 's_cardSetNames'
                   WHERE sr.set_id = %s""",
                (set_id,),
            )
            row = cur.fetchone()
            if row is not None:
                set_info = {
                    "is_wild": row[0],
                    "is_standard": row[1],
                    "enum_name": row[2],
                    "release_order": row[3],
                    "is_collectible": row[4],
                    "is_expansion": row[5],
                    "craftable_when_wild": row[6],
                    "set_filter_event": row[7],
                    "standard_event": row[8],
                    "name": row[9] or "",
                }

        # ── has_image (+ variants) ──
        has_image = (_CARD_IMAGES_DIR / f"{dbf_id}.webp").exists()
        has_hero_image = (_CARD_IMAGES_DIR / f"{dbf_id}_hero.webp").exists()
        has_bgs_image = (_CARD_IMAGES_DIR / f"{dbf_id}_bgs.webp").exists()

        return {
            "dbf_id": card_dbf_id,
            "guid": guid,
            "set_id": set_id,
            "name": name,
            "stats": stats,
            "identity": identity,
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
            "card_text": card_text,
        }

    finally:
        conn.close()


@router.post("/cards/{dbf_id}/queue-regen")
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
