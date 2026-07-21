"""Card text pipeline debugger API — trace rendering steps for debugging."""

import inspect
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from psycopg2.extras import register_composite

from ...infra.pg import connect
from ...pipeline.card_text.renderer.builders import BUILDERS
from ...pipeline.card_text.renderer.common import (
    common_pipeline as _original_common_pipeline,
    strip_bonus_markers,
    parse_language_rules,
    _normalize_newlines,
)
from ...pipeline.card_text.main import strip_html_tags, brace_escape
from ...infra.locale_text import LOCALES

router = APIRouter(prefix="/api")

_FULL_CS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "artifacts" / "full_cs"
_BUILDERS_PATH = Path(__file__).resolve().parent.parent.parent / "pipeline" / "card_text" / "renderer" / "builders.py"

# ── Builder type metadata ──────────────────────────────────────────────────────

def _build_type_names() -> dict[int, str]:
    """Parse builders.py source to extract enum names from BUILDERS dict comments."""
    try:
        src = _BUILDERS_PATH.read_text(encoding="utf-8")
    except OSError:
        return {}
    names = {}
    for m in re.finditer(r"(\d+):\s+build_\w+,\s*#\s*(\w+)", src):
        names[int(m.group(1))] = m.group(2)
    return names


_BUILDER_TYPE_NAMES = _build_type_names()


def _load_cs_class_map() -> dict[int, str]:
    """Parse CardTextBuilderFactory.cs to build builder_type -> C# class name."""
    factory_path = _FULL_CS_DIR / "CardTextBuilderFactory.cs"
    if not factory_path.exists():
        return {}

    text = factory_path.read_text(encoding="utf-8", errors="replace")
    name_to_type = {v: k for k, v in _BUILDER_TYPE_NAMES.items()}

    mapping: dict[int, str] = {}
    pattern = re.compile(
        r"case\s+Assets\.Card\.CardTextBuilderType\.(\w+)\s*:\s*\n\s*return\s+new\s+(\w+)\(\)"
    )
    for m in pattern.finditer(text):
        enum_name = m.group(1)
        class_name = m.group(2)
        btype = name_to_type.get(enum_name)
        if btype is not None:
            mapping[btype] = class_name

    # DEFAULT (type 0) is the 'default' case — not matched by regex
    mapping[0] = "CardTextBuilder"
    return mapping


_CS_CLASS_MAP = _load_cs_class_map()

# ── Endpoints ──────────────────────────────────────────────────────────────────


@router.get("/card-text-debug/types")
def list_builder_types():
    """List all builder types with card counts for latest version."""
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("""
            SELECT ct.text_builder_type, COUNT(*) AS card_count
            FROM card_text ct
            WHERE ct.version_id = (SELECT MAX(id) FROM version)
            GROUP BY ct.text_builder_type
            ORDER BY ct.text_builder_type
        """)
        types = [
            {
                "type": row[0],
                "name": _BUILDER_TYPE_NAMES.get(row[0], f"UNKNOWN_{row[0]}"),
                "card_count": row[1],
            }
            for row in cur.fetchall()
        ]
        return {"types": types}
    finally:
        con.close()


@router.get("/card-text-debug/cards")
def list_cards(
    builder_type: int = Query(...),
    page: int = Query(1, ge=1),
    per_page: int = Query(100, ge=1, le=500),
):
    """List cards of a given builder_type, excluding blacklisted card types."""
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("""
            SELECT COUNT(*)
            FROM card_text ct
            LEFT JOIN card_tag ctype ON ctype.dbf_id = ct.dbf_id
              AND ctype.version_id = ct.version_id AND ctype.tag_id = 202
            WHERE ct.version_id = (SELECT MAX(id) FROM version)
              AND ct.text_builder_type = %s
              AND (ctype.tag_value IS NULL OR ctype.tag_value NOT IN (6, 12, 22, 45))
        """, (builder_type,))
        total = cur.fetchone()[0]

        offset = (page - 1) * per_page
        cur.execute("""
            SELECT ct.dbf_id, (cad.m_name)."zhCN" AS name
            FROM card_text ct
            JOIN card_asset_data cad ON cad.m_id = ct.dbf_id AND cad.version_id = ct.version_id
            LEFT JOIN card_tag ctype ON ctype.dbf_id = ct.dbf_id
              AND ctype.version_id = ct.version_id AND ctype.tag_id = 202
            WHERE ct.version_id = (SELECT MAX(id) FROM version)
              AND ct.text_builder_type = %s
              AND (ctype.tag_value IS NULL OR ctype.tag_value NOT IN (6, 12, 22, 45))
            ORDER BY ct.dbf_id
            LIMIT %s OFFSET %s
        """, (builder_type, per_page, offset))
        cards = [
            {"dbf_id": row[0], "name": row[1] or ""}
            for row in cur.fetchall()
        ]
        return {"cards": cards, "total": total, "page": page, "per_page": per_page}
    finally:
        con.close()


@router.get("/card-text-debug/builder/{builder_type}")
def get_builder_sources(builder_type: int):
    """Return source code for a builder type — no per-card data needed."""
    builder_fn = BUILDERS.get(builder_type, BUILDERS[0])
    enum_name = _BUILDER_TYPE_NAMES.get(builder_type, "UNKNOWN")

    try:
        py_builder = inspect.getsource(builder_fn)
        py_builder_line = inspect.getsourcelines(builder_fn)[1]
    except (OSError, TypeError):
        py_builder = ""
        py_builder_line = 0

    try:
        py_common = inspect.getsource(_original_common_pipeline)
    except (OSError, TypeError):
        py_common = ""

    cs_class_name = _CS_CLASS_MAP.get(builder_type, "")
    cs_source = ""
    if cs_class_name:
        cs_file = _FULL_CS_DIR / f"{cs_class_name}.cs"
        if cs_file.exists():
            cs_source = cs_file.read_text(encoding="utf-8", errors="replace")

    factory_source = ""
    factory_path = _FULL_CS_DIR / "CardTextBuilderFactory.cs"
    if factory_path.exists():
        factory_source = factory_path.read_text(encoding="utf-8", errors="replace")

    return {
        "builder_type": builder_type,
        "builder_name": builder_fn.__name__,
        "builder_enum_name": enum_name,
        "builder_cs_class": cs_class_name,
        "sources": {
            "python_builder": py_builder,
            "python_builder_line": py_builder_line,
            "python_common": py_common,
            "cs_source": cs_source,
            "cs_file": f"{cs_class_name}.cs" if cs_class_name else "",
            "factory_source": factory_source,
        },
    }


@router.get("/card-text-debug/{dbf_id}")
def get_pipeline_trace(dbf_id: int):
    """Run the card text pipeline for a specific card and return the full trace."""
    con = connect()
    try:
        cur = con.cursor()
        register_composite("locale_text", con, globally=True)
        cur.execute("SELECT MAX(id) FROM version")
        vid_row = cur.fetchone()
        if vid_row is None or vid_row[0] is None:
            raise HTTPException(404, "No versions in database")
        version_id = vid_row[0]

        cur.execute(
            "SELECT m_id, m_textinhand, m_cardtextbuildertype, m_noteminiguid "
            "FROM card_asset_data WHERE m_id = %s AND version_id = %s",
            (dbf_id, version_id),
        )
        row = cur.fetchone()
        if row is None:
            raise HTTPException(404, f"Card {dbf_id} not found")

        m_id, m_textinhand, m_cardtextbuildertype, m_noteminiguid = row
        m_text_in_hand = m_textinhand._asdict() if m_textinhand is not None else {}

        cur.execute(
            "SELECT tag_id, tag_value FROM card_tag WHERE dbf_id = %s AND version_id = %s",
            (dbf_id, version_id),
        )
        tags = {str(tag_id): tag_value for tag_id, tag_value in cur.fetchall()}
    finally:
        con.close()

    card_data = {
        "CARD": {
            "m_ID": dbf_id,
            "m_textInHand": m_text_in_hand,
            "m_cardTextBuilderType": m_cardtextbuildertype or 0,
            "m_noteMiniGuid": m_noteminiguid or "",
        },
        "tags": tags,
    }

    builder_type = card_data["CARD"]["m_cardTextBuilderType"]
    builder_fn = BUILDERS.get(builder_type)
    if builder_fn is None:
        builder_fn = BUILDERS[0]
        builder_type = 0
    builder_fn_name = builder_fn.__name__

    # Run pipeline with monkey-patched common_pipeline to capture intermediates
    import src.pipeline.card_text.renderer.common as common_mod
    import src.pipeline.card_text.renderer.builders as builders_mod

    captured_input: list[str | None] = [None]
    captured_steps: dict[str, dict[str, str | None]] = {
        "remove_x": {"input": None, "output": None},
        "strip_bonus_markers": {"input": None, "output": None},
        "parse_language_rules": {"input": None, "output": None},
        "normalize_newlines": {"input": None, "output": None},
    }

    def trace_common_pipeline(text: str) -> str:
        captured_input[0] = text
        t1 = text.replace("[x]", "")
        captured_steps["remove_x"]["input"] = text
        captured_steps["remove_x"]["output"] = t1
        t2 = strip_bonus_markers(t1)
        captured_steps["strip_bonus_markers"]["input"] = t1
        captured_steps["strip_bonus_markers"]["output"] = t2
        t3 = parse_language_rules(t2)
        captured_steps["parse_language_rules"]["input"] = t2
        captured_steps["parse_language_rules"]["output"] = t3
        return t3

    common_mod.common_pipeline = trace_common_pipeline
    builders_mod.common_pipeline = trace_common_pipeline
    try:
        locales_data = {}
        for loc in LOCALES:
            raw_text = m_text_in_hand.get(loc, "")
            if not raw_text:
                locales_data[loc] = None
                continue
            html_text = builder_fn(card_data, loc)
            locales_data[loc] = {
                "raw_text": raw_text,
                "builder_pre_pipeline": captured_input[0] or "",
                "html_text": _normalize_newlines(html_text),
                "plain_text": _normalize_newlines(strip_html_tags(html_text)),
                "export_text": brace_escape(html_text),
                "common_steps": {k: dict(v) for k, v in captured_steps.items()},
            }
    finally:
        common_mod.common_pipeline = _original_common_pipeline
        builders_mod.common_pipeline = _original_common_pipeline

    cs_class_name = _CS_CLASS_MAP.get(builder_type, "")

    return {
        "dbf_id": dbf_id,
        "name": m_text_in_hand.get("zhCN", ""),
        "builder_type": builder_type,
        "builder_name": builder_fn_name,
        "builder_enum_name": _BUILDER_TYPE_NAMES.get(builder_type, "UNKNOWN"),
        "builder_cs_class": cs_class_name,
        "locales": locales_data,
        "tags": {int(k): v for k, v in tags.items()},
    }
