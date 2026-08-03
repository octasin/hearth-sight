"""Version history diff — compare all adjacent version pairs for a card.

Queries each table once across all versions, groups by version_id,
then compares adjacent pairs in Python.  Only pairs with actual changes
are included in the output.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def _tag_meta(tag_id: int, tag_registry_data: dict) -> dict[str, str]:
    meta = tag_registry_data.get(str(tag_id), {})
    return {
        "game_tag_name": meta.get("game_tag_name", ""),
        "display_name": meta.get("name", ""),
        "type": meta.get("type", "unknown"),
        "enum_ref": meta.get("enum_ref") or "",
        "bit_enum": meta.get("bit_enum") or "",
    }


def _resolve_label(tag_id: int, value: int | None, tag_registry_data: dict, tag_enum) -> str | None:
    if value is None:
        return None
    meta = _tag_meta(tag_id, tag_registry_data)
    variant = meta["enum_ref"] or meta["bit_enum"]
    if not variant:
        return None
    if meta["type"] == "bitfield":
        bits = tag_enum.parse_bitfield(variant, value)
        return " | ".join(b["label"] for b in bits) if bits else None
    label = tag_enum.get_label(variant, value)
    return label if label else None


def _diff_tags(
    old_tags: dict[int, int],
    new_tags: dict[int, int],
    tag_registry_data: dict,
    tag_enum,
) -> list[dict[str, Any]]:
    """Compare tags between two versions.  Only returns entries that changed."""
    all_ids = set(old_tags) | set(new_tags)
    result: list[dict[str, Any]] = []

    for tid in sorted(all_ids):
        old_val = old_tags.get(tid)
        new_val = new_tags.get(tid)
        if old_val == new_val:
            continue

        meta = _tag_meta(tid, tag_registry_data)
        result.append({
            "tag_id": tid,
            "name": meta["game_tag_name"],
            "display_name": meta["display_name"],
            "type": meta["type"],
            "changed": True,
            "old_value": old_val,
            "new_value": new_val,
            "old_label": _resolve_label(tid, old_val, tag_registry_data, tag_enum),
            "new_label": _resolve_label(tid, new_val, tag_registry_data, tag_enum),
        })

    return result


def _diff_asset(
    old_asset: dict[str, Any],
    new_asset: dict[str, Any],
) -> list[dict[str, Any]]:
    """Compare asset fields between two versions.  Only returns entries that changed."""
    all_keys = set(old_asset) | set(new_asset)
    result: list[dict[str, Any]] = []

    for key in sorted(all_keys):
        ov = old_asset.get(key)
        nv = new_asset.get(key)
        if ov == nv:
            continue
        result.append({
            "field": key,
            "changed": True,
            "old_value": ov,
            "new_value": nv,
        })

    return result


def _diff_text(
    old_text: dict[str, Any] | None,
    new_text: dict[str, Any] | None,
    builder_type_names: dict[int, str] | None = None,
) -> list[dict[str, Any]]:
    """Compare card_text fields between two versions.  Only returns entries that changed."""
    if old_text is None and new_text is None:
        return []

    text_fields = ["raw_text", "html_text", "export_text", "plain_text"]
    result: list[dict[str, Any]] = []

    for field in text_fields:
        ov = old_text.get(field) if old_text else ""
        nv = new_text.get(field) if new_text else ""
        if ov != nv:
            result.append({
                "field": field,
                "changed": True,
                "old_value": ov,
                "new_value": nv,
            })

    old_bt = old_text.get("text_builder_type") if old_text else None
    new_bt = new_text.get("text_builder_type") if new_text else None
    if old_bt != new_bt:
        entry: dict[str, Any] = {
            "field": "text_builder_type",
            "changed": True,
            "old_value": old_bt,
            "new_value": new_bt,
        }
        if builder_type_names is not None:
            entry["old_label"] = builder_type_names.get(old_bt, "") if old_bt is not None else ""
            entry["new_label"] = builder_type_names.get(new_bt, "") if new_bt is not None else ""
        result.append(entry)

    return result


def _diff_set(
    old_set_id: int | None,
    new_set_id: int | None,
    set_registry,
    locale: str = "zhCN",
) -> dict[str, Any]:
    """Compare set assignment between two versions."""
    changed = old_set_id != new_set_id
    return {
        "changed": changed,
        "old_set_id": old_set_id,
        "new_set_id": new_set_id,
        "old_name": set_registry.name(old_set_id, locale) if old_set_id is not None else None,
        "new_name": set_registry.name(new_set_id, locale) if new_set_id is not None else None,
    }


_TEXT_BODY_FIELDS = {"raw_text", "html_text", "export_text", "plain_text"}


def _enrich_text_diffs(text_entries: list[dict[str, Any]]) -> None:
    """Add ``diff_html`` to text body field entries via character-level diff."""
    from src.server.api.text_diff import diff_version_text

    for entry in text_entries:
        if entry["field"] in _TEXT_BODY_FIELDS:
            old = entry.get("old_value") or ""
            new = entry.get("new_value") or ""
            entry["diff_html"] = diff_version_text(old, new)


def _enrich_asset_diffs(asset_entries: list[dict[str, Any]]) -> None:
    """Add ``diff_html`` to asset string/locale_string field entries."""
    from src.server.api.text_diff import diff_version_text
    from src.server.infra.card_asset_registry import card_asset_registry

    # Build case-insensitive lookup: PG column names are lowercase,
    # card_asset_registry keys are camelCase (e.g. m_textInHand vs m_textinhand).
    fields_meta = card_asset_registry.data.get("fields", {})
    type_by_lower: dict[str, str] = {
        k.lower(): v.get("type", "") for k, v in fields_meta.items()
    }
    for entry in asset_entries:
        field_type = type_by_lower.get(entry["field"].lower(), "")
        if field_type in ("string", "locale_string"):
            old = entry.get("old_value")
            new = entry.get("new_value")
            if entry["field"].lower() == "m_noteminiguid":
                continue
            if isinstance(old, str) or isinstance(new, str):
                entry["diff_html"] = diff_version_text(old or "", new or "")


def build_history(dbf_id: int, conn) -> dict[str, Any]:
    """Build full version history diff for a card.

    Queries card_tag, card_asset_data, card_text, card_set across all
    versions in individual queries, groups by version_id, then compares
    adjacent version pairs.  Only pairs with actual changes appear in
    the ``history`` list.
    """
    import psycopg2.extras
    from src.infra.builder_type_registry import get_builder_type_names
    from src.server.infra.tag_enum import tag_enum
    from src.server.infra.tag_registry import tag_registry
    from src.server.infra.set_registry import set_registry

    try:
        psycopg2.extras.register_composite("locale_text", conn, globally=True)
    except Exception:
        pass  # best-effort; hasattr(val, "_fields") fallback still works

    try:
        builder_type_names = get_builder_type_names()
        if not isinstance(builder_type_names, dict):
            builder_type_names = {}
    except Exception:
        builder_type_names = {}

    # ── 1. Versions (sequential — needed for early exit) ──
    cur = conn.cursor()
    cur.execute(
        """SELECT v.id, v.version_name
           FROM card_asset_data cad
           JOIN version v ON v.id = cad.version_id
           WHERE cad.m_id = %s
           ORDER BY v.id ASC""",
        (dbf_id,),
    )
    version_rows = cur.fetchall()
    versions = [{"version_id": r[0], "version_name": r[1]} for r in version_rows]

    if len(versions) < 2:
        return {"dbf_id": dbf_id, "versions": versions, "history": []}

    # ── 2. All data queries (sequential, raw composite → extract zhCN in Python) ──

    cur.execute(
        """SELECT * FROM card_asset_data
           WHERE m_id = %s ORDER BY version_id""",
        (dbf_id,),
    )
    asset_col_names = [d[0] for d in cur.description]
    asset_by_version: dict[int, dict[str, Any]] = {}
    for row in cur.fetchall():
        row_dict: dict[str, Any] = {}
        for i, cn in enumerate(asset_col_names):
            if cn in ("version_id", "m_id"):
                continue
            val = row[i]
            if hasattr(val, "_fields"):
                row_dict[cn] = getattr(val, "zhCN", "") or ""
            else:
                row_dict[cn] = val
        asset_by_version[row[asset_col_names.index("version_id")]] = row_dict

    cur.execute(
        """SELECT version_id, tag_id, origin_value
           FROM card_tag WHERE dbf_id = %s
           ORDER BY version_id, tag_id""",
        (dbf_id,),
    )
    tags_by_version: dict[int, dict[int, int]] = defaultdict(dict)
    for row in cur.fetchall():
        tags_by_version[row[0]][row[1]] = row[2]

    cur.execute(
        """SELECT version_id, text_builder_type,
                  raw_text, html_text, plain_text, export_text
           FROM card_text WHERE dbf_id = %s
           ORDER BY version_id""",
        (dbf_id,),
    )
    text_by_version: dict[int, dict[str, Any]] = {}
    for r in cur.fetchall():
        def _loc(v):
            return (v.zhCN if hasattr(v, "zhCN") else (v or ""))
        text_by_version[r[0]] = {
            "text_builder_type": r[1],
            "raw_text": _loc(r[2]),
            "html_text": _loc(r[3]),
            "plain_text": _loc(r[4]),
            "export_text": _loc(r[5]),
        }

    cur.execute(
        """SELECT version_id, set_id
           FROM card_set WHERE dbf_id = %s
           ORDER BY version_id""",
        (dbf_id,),
    )
    set_by_version: dict[int, int | None] = {
        r[0]: r[1] for r in cur.fetchall()
    }

    # ── 6. Compare adjacent pairs ──
    tag_meta_data = tag_registry.data.get("tags", {})

    history: list[dict[str, Any]] = []
    for i in range(len(versions) - 1):
        from_v = versions[i]
        to_v = versions[i + 1]
        fid = from_v["version_id"]
        tid = to_v["version_id"]

        tags = _diff_tags(
            tags_by_version.get(fid, {}),
            tags_by_version.get(tid, {}),
            tag_meta_data,
            tag_enum,
        )
        asset = _diff_asset(
            asset_by_version.get(fid, {}),
            asset_by_version.get(tid, {}),
        )
        text = _diff_text(
            text_by_version.get(fid),
            text_by_version.get(tid),
            builder_type_names,
        )

        # Enrich text body changes with character-level diff_html
        _enrich_text_diffs(text)

        # Enrich asset string/locale_string changes with character-level diff_html
        _enrich_asset_diffs(asset)

        set_diff = _diff_set(
            set_by_version.get(fid),
            set_by_version.get(tid),
            set_registry,
        )

        has_changes = bool(tags or asset or text or set_diff["changed"])
        if has_changes:
            history.append({
                "from": from_v,
                "to": to_v,
                "tags": tags,
                "asset": asset,
                "text": text,
                "set": set_diff,
            })

    return {"dbf_id": dbf_id, "versions": versions, "history": history}
