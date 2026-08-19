"""Composite field computation — reads composites.toml, computes field values for a card."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from .pg import connect

_COMPOSITES_PATH = Path(__file__).resolve().parent.parent.parent / "config" / "composites.toml"


class CompositeEngine:
    """Compute composite field values for a given card (dbf_id).

    Usage::

        engine = CompositeEngine()
        values = engine.compute(48198)  # -> {"bg_disabled_races": [20, 21], ...}
    """

    def __init__(self) -> None:
        self._defs: dict[str, dict] = {}
        self._load()

    def _load(self) -> None:
        if not _COMPOSITES_PATH.exists():
            return
        with open(_COMPOSITES_PATH, "rb") as f:
            data = tomllib.load(f)
        self._defs = data.get("fields", {})

    @property
    def fields(self) -> dict[str, dict]:
        """Return all composite field definitions."""
        return dict(self._defs)

    def compute(self, dbf_id: int) -> dict[str, Any]:
        """Compute all composite field values for a card. Returns {col_name: value}."""
        if not self._defs:
            return {}
        conn = connect()
        try:
            result: dict[str, Any] = {}
            for col, field in self._defs.items():
                val = self._compute_one(conn, dbf_id, field)
                if val is not None:
                    result[col] = val
            return result
        finally:
            conn.close()

    def compute_one(self, dbf_id: int, col: str) -> Any:
        """Compute a single composite field for a card."""
        field = self._defs.get(col)
        if not field:
            return None
        conn = connect()
        try:
            return self._compute_one(conn, dbf_id, field)
        finally:
            conn.close()

    def _compute_one(self, conn, dbf_id: int, field: dict) -> Any:
        ftype = field.get("type", "")
        if ftype in ("enum_set", "id_set"):
            sources = field.get("sources", [])
            return _compute_fills(conn, dbf_id, sources)
        elif ftype == "label_set":
            sources = field.get("sources", [])
            return _compute_label_fills(conn, dbf_id, sources)
        elif ftype == "boolean":
            sources = field.get("sources", [])
            return _compute_boolean_sources(conn, dbf_id, sources)
        elif ftype == "number":
            src = field.get("source", {})
            return _compute_direct(conn, dbf_id, src)
        return None


def _compute_fills(conn, dbf_id: int, sources: list) -> list[int] | None:
    """Compute enum_set/id_set fills: each entry independently contributes to set."""
    cur = conn.cursor()
    result: list[int] = []
    for entry in sources:
        if not isinstance(entry, dict):
            continue
        tag_id = entry.get("id")
        if tag_id is None:
            continue
        cur.execute(
            "SELECT value FROM card_tag WHERE dbf_id = %s AND tag_id = %s AND value > 0",
            (dbf_id, tag_id),
        )
        row = cur.fetchone()
        if row:
            result.append(row[0])
    cur.close()
    return result if result else None


def _compute_boolean_sources(conn, dbf_id: int, sources: list) -> bool | None:
    """Compute boolean field with OR-of-AND-groups sources."""
    if not sources:
        return None
    cur = conn.cursor()
    # sources is list[list[dict]] — OR of AND groups
    for group in sources:
        if not isinstance(group, list):
            continue
        group_match = True
        for entry in group:
            if not isinstance(entry, dict):
                continue
            tag_id = entry.get("id")
            if tag_id is None:
                continue
            cur.execute(
                "SELECT value FROM card_tag WHERE dbf_id = %s AND tag_id = %s AND value >= 1",
                (dbf_id, tag_id),
            )
            if cur.fetchone() is None:
                group_match = False
                break
        if group_match:
            cur.close()
            return True
    cur.close()
    return False


def _compute_label_fills(conn, dbf_id: int, sources: list) -> list[str] | None:
    """Compute label_set fills: each entry contributes a name string to set."""
    cur = conn.cursor()
    result: list[str] = []
    for entry in sources:
        if not isinstance(entry, dict):
            continue
        tag_id = entry.get("id")
        if tag_id is None:
            continue
        cur.execute(
            "SELECT value FROM card_tag WHERE dbf_id = %s AND tag_id = %s AND value > 0",
            (dbf_id, tag_id),
        )
        if cur.fetchone():
            label = entry.get("name", f"tag_{tag_id}")
            result.append(label)
    cur.close()
    return result if result else None


def _compute_direct(conn, dbf_id: int, source: dict) -> Any:
    """Compute direct tag value with optional default."""
    tag_id = source.get("id")
    if tag_id is None:
        return None
    cur = conn.cursor()
    cur.execute(
        "SELECT value FROM card_tag WHERE dbf_id = %s AND tag_id = %s",
        (dbf_id, tag_id),
    )
    row = cur.fetchone()
    cur.close()
    if row:
        return row[0]
    if "default" in source:
        return source["default"]
    return None


# Module-level singleton
_engine: CompositeEngine | None = None


def get_engine() -> CompositeEngine:
    global _engine
    if _engine is None:
        _engine = CompositeEngine()
    return _engine
