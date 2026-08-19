"""Tag cards API — 按 tag 查询关联卡牌列表 + 版本趋势。"""

from typing import Any

from fastapi import APIRouter, HTTPException, Query

from src.infra.paths import paths
from src.infra.pg import connect
from src.server.infra.tag_registry import tag_registry as _tag_registry

router = APIRouter(prefix="/api")

_CARD_IMAGES_DIR = paths.root() / "artifacts" / "card_images" / "current"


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
    tag = _tag_registry.data.get("tags", {}).get(str(tag_id))
    if tag is None:
        raise HTTPException(404, f"tag {tag_id} not found")

    tag_type = tag.get("type", "unknown")
    enum_ref = tag.get("enum_ref", "")
    bit_enum = tag.get("bit_enum", "")

    conn = connect()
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

        # Batch lookups for enrichment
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

        if value_filter or scope:
            cur.execute(
                f"SELECT COUNT(*) FROM card_tag ct WHERE {where_clause}",
                params,
            )
            total = cur.fetchone()[0]
        else:
            total = tag.get("card_count", 0)

        # Enrich value labels from tag_enum
        value_labels: dict[str, str] = {}
        label_variant = enum_ref if tag_type == "enum" else (bit_enum if tag_type == "bitfield" else "")
        if label_variant:
            try:
                cur.execute(
                    "SELECT value, (label).\"zhCN\" FROM tag_enum WHERE variant = %s",
                    (label_variant,),
                )
                if tag_type == "bitfield":
                    for row2 in cur.fetchall():
                        if row2[0] > 0:
                            value_labels[str(1 << (row2[0] - 1))] = row2[1]
                else:
                    value_labels = {str(row2[0]): row2[1] for row2 in cur.fetchall()}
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

    conn = connect()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT v.version_name,
                   COALESCE(ts.card_count, 0),
                   COALESCE(ts.non_zero_count, 0),
                   COALESCE(ts.eq1_count, 0),
                   COALESCE(ts.distinct_count, 0)
            FROM version v
            LEFT JOIN tag_stats ts ON ts.version_id = v.id AND ts.tag_id = %s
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
