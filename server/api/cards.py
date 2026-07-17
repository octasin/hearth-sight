"""Card detail API — single card full data with tags, text, version info."""

import tomllib
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException

from ...infra.pg import connect

router = APIRouter(prefix="/api")

_REGISTRY_PATH = Path(__file__).resolve().parent.parent.parent.parent / "config" / "tag_registry.toml"
_CARD_IMAGES_DIR = Path(__file__).resolve().parent.parent.parent.parent / "artifacts" / "card_images" / "current"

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


def _load_registry() -> dict[str, Any]:
    with open(_REGISTRY_PATH, "rb") as f:
        return tomllib.load(f)


def _get_pg() -> Any:
    return connect()


@router.get("/cards/{dbf_id}")
def get_card_detail(dbf_id: int):
    registry = _load_registry()
    tag_meta = registry.get("tags", {})

    conn = _get_pg()
    try:
        cur = conn.cursor()

        # ── Latest version ──
        cur.execute("SELECT MAX(id) FROM version")
        version_id = cur.fetchone()[0]
        if version_id is None:
            raise HTTPException(404, "No versions in database")

        # ── card_asset_data ──
        cur.execute(
            """SELECT m_id, m_noteminiguid, set_id,
                      (m_name)."zhCN" AS name,
                      (m_flavortext)."zhCN" AS flavor_text,
                      m_artistname
               FROM card_asset_data
               WHERE m_id = %s AND version_id = %s""",
            (dbf_id, version_id),
        )
        raw_row = cur.fetchone()
        if raw_row is None:
            raise HTTPException(404, f"Card {dbf_id} not found in version {version_id}")

        card_dbf_id, guid, set_id, name, flavor_text, artist_name = raw_row

        # ── Tags ──
        cur.execute(
            """SELECT tag_id, tag_value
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
            tid_str = str(tag_id)

            meta = tag_meta.get(tid_str, {})
            tag_name = meta.get("game_tag_name", "")
            tag_type = meta.get("type", "unknown")
            enum_ref = meta.get("enum_ref", "")
            bit_enum = meta.get("bit_enum", "")

            entry: dict[str, Any] = {
                "id": tag_id,
                "value": tag_value,
                "name": tag_name,
                "type": tag_type,
                "enum_ref": enum_ref or None,
                "bit_enum": bit_enum or None,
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

        # ── card_text ──
        cur.execute(
            """SELECT (plain_text)."zhCN" AS plain_text,
                      (export_text)."zhCN" AS export_text
               FROM card_text
               WHERE dbf_id = %s AND version_id = %s""",
            (dbf_id, version_id),
        )
        text_row = cur.fetchone()
        text_plain = text_row[0] if text_row else ""
        text_export = text_row[1] if text_row else ""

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
                    for bit_val, label in sorted(labels.items()):
                        if bit_val != 0 and (v & bit_val) == bit_val:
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
                    for bit_val, label in sorted(labels.items()):
                        if bit_val != 0 and (v & bit_val) == bit_val:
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
                    """SELECT tag_id, tag_value FROM card_tag
                       WHERE dbf_id = %s AND version_id = %s""",
                    (dbf_id, prev_id),
                )
                prev_tags = {row[0]: row[1] for row in cur.fetchall()}

                cur.execute(
                    """SELECT (export_text)."zhCN" FROM card_text
                       WHERE dbf_id = %s AND version_id = %s""",
                    (dbf_id, prev_id),
                )
                prev_text_row = cur.fetchone()
                prev_text = prev_text_row[0] if prev_text_row else ""

                curr_tags = {t["id"]: t["value"] for t in tags}
                if curr_tags != prev_tags or text_export != (prev_text or ""):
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
                    # Add text diff
                    if text_export != (prev_text or ""):
                        diff_tags.append({
                            "id": 0,
                            "name": "TEXT",
                            "old": prev_text or None,
                            "new": text_export,
                        })
                else:
                    status = "unchanged"

        # ── has_image ──
        has_image = (_CARD_IMAGES_DIR / f"{dbf_id}.webp").exists()

        return {
            "dbf_id": card_dbf_id,
            "guid": guid,
            "set_id": set_id,
            "name": name,
            "flavor_text": flavor_text,
            "artist_name": artist_name,
            "text": text_plain,
            "stats": stats,
            "identity": identity,
            "tags": tags,
            "version_name": version_name,
            "first_seen_version": first_seen,
            "status": status,
            "diff_tags": diff_tags,
            "has_image": has_image,
        }

    finally:
        conn.close()
