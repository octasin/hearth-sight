"""Card text pipeline debugger API — builder source code and card listing."""

import inspect
import re

from fastapi import APIRouter, Query
from src.infra.paths import paths
from src.infra.pg import connect
from src.pipeline.card_text.renderer.builders import BUILDERS
from src.pipeline.card_text.renderer.common import common_pipeline as _original_common_pipeline
from src.server.infra.game_tag import CardType

router = APIRouter(prefix="/api")

_FULL_CS_DIR = paths.root() / "artifacts" / "full_cs"
_CARD_IMAGES_DIR = paths.root() / "artifacts" / "card_images" / "current"

_HIDDEN_CARD_TYPES = (
    CardType.ENCHANTMENT,
    CardType.GAME_MODE_BUTTON,
    CardType.MOVE_MINION_HOVER_TARGET,
    CardType.PET,
)

# ── Builder type metadata ──────────────────────────────────────────────────────

def _load_type_names() -> dict[int, str]:
    """Load CardTextBuilderType enum via enum_extractor. Returns {} on failure."""
    from src.infra.builder_type_registry import get_builder_type_names
    from src.infra.enum_extractor import enum_extractor
    result = get_builder_type_names()
    if enum_extractor.is_error(result):
        return {}
    return result


_BUILDER_TYPE_NAMES = _load_type_names()


def _load_cs_class_map() -> dict[int, str]:
    """Parse CardTextBuilderFactory.cs to build builder_type -> C# class name."""
    factory_path = _FULL_CS_DIR / "CardTextBuilderFactory.cs"
    if not factory_path.exists():
        return {}

    text = factory_path.read_text(encoding="utf-8", errors="replace")
    name_to_type = {v: k for k, v in _BUILDER_TYPE_NAMES.items()}

    mapping: dict[int, str] = {}
    pattern = re.compile(
        r"case\s+Assets\.Card\.CardTextBuilderType\.(\w+)\s*:.*?new\s+(\w+)\(\)",
        re.DOTALL,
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
def list_builder_types(version_id: int | None = Query(None)):
    """List all builder types with card counts for latest version."""
    con = connect()
    try:
        cur = con.cursor()
        if version_id is None:
            cur.execute("SELECT MAX(id) FROM version")
            vid = cur.fetchone()[0]
        else:
            vid = version_id
        cur.execute(
            "SELECT ct.text_builder_type, COUNT(*) AS card_count"
            " FROM card_text ct"
            " WHERE ct.version_id = %s"
            " GROUP BY ct.text_builder_type"
            " ORDER BY ct.text_builder_type",
            (vid,),
        )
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
    version_id: int | None = Query(None),
    show_hidden: bool = Query(False),
):
    """List cards of a given builder_type. Set show_hidden=true to include
    invisible card types (ENCHANTMENT, GAME_MODE_BUTTON, MOVE_MINION_HOVER_TARGET, PET)."""
    con = connect()
    try:
        cur = con.cursor()
        if version_id is None:
            cur.execute("SELECT MAX(id) FROM version")
            vid = cur.fetchone()[0]
        else:
            vid = version_id

        offset = (page - 1) * per_page

        # ── card_text first (batch: collect dbf_ids → bulk lookup) ──

        if show_hidden:
            cur.execute(
                "SELECT COUNT(*)"
                " FROM card_text ct"
                " WHERE ct.version_id = %s"
                "   AND ct.text_builder_type = %s",
                (vid, builder_type),
            )
            total = cur.fetchone()[0]
            cur.execute(
                "SELECT ct.dbf_id"
                " FROM card_text ct"
                " WHERE ct.version_id = %s"
                "   AND ct.text_builder_type = %s"
                " ORDER BY ct.dbf_id"
                " LIMIT %s OFFSET %s",
                (vid, builder_type, per_page, offset),
            )
        else:
            cur.execute(
                "SELECT COUNT(*)"
                " FROM card_text ct"
                " LEFT JOIN card_tag ctype ON ctype.dbf_id = ct.dbf_id"
                "   AND ctype.version_id = ct.version_id AND ctype.tag_id = 202"
                " WHERE ct.version_id = %s"
                "   AND ct.text_builder_type = %s"
                "   AND (ctype.value IS NULL OR ctype.value NOT IN %s)",
                (vid, builder_type, _HIDDEN_CARD_TYPES),
            )
            total = cur.fetchone()[0]
            cur.execute(
                "SELECT ct.dbf_id"
                " FROM card_text ct"
                " LEFT JOIN card_tag ctype ON ctype.dbf_id = ct.dbf_id"
                "   AND ctype.version_id = ct.version_id AND ctype.tag_id = 202"
                " WHERE ct.version_id = %s"
                "   AND ct.text_builder_type = %s"
                "   AND (ctype.value IS NULL OR ctype.value NOT IN %s)"
                " ORDER BY ct.dbf_id"
                " LIMIT %s OFFSET %s",
                (vid, builder_type, _HIDDEN_CARD_TYPES, per_page, offset),
            )
        dbf_ids = [r[0] for r in cur.fetchall()]

        cards: list[dict] = []
        if dbf_ids:
            cur.execute(
                "SELECT m_id, (m_name).\"zhCN\" FROM card_asset_data"
                " WHERE version_id = %s AND m_id = ANY(%s)",
                (vid, dbf_ids),
            )
            name_map = {r[0]: r[1] for r in cur.fetchall()}

            cur.execute(
                "SELECT dbf_id, set_id FROM card_set"
                " WHERE version_id = %s AND dbf_id = ANY(%s)",
                (vid, dbf_ids),
            )
            set_map = {r[0]: r[1] for r in cur.fetchall()}

            cur.execute(
                "SELECT dbf_id, value FROM card_tag"
                " WHERE version_id = %s AND tag_id = 380 AND dbf_id = ANY(%s)",
                (vid, dbf_ids),
            )
            hp_map = {r[0]: r[1] for r in cur.fetchall()}

            for dbf_id in dbf_ids:
                hp_id = hp_map.get(dbf_id)
                cards.append({
                    "dbf_id": dbf_id,
                    "name": name_map.get(dbf_id) or "",
                    "set_id": set_map.get(dbf_id),
                    "hero_power_dbf_id": hp_id,
                    "has_image": (_CARD_IMAGES_DIR / f"{dbf_id}.webp").exists(),
                    "has_hero_image": (_CARD_IMAGES_DIR / f"{dbf_id}_hero.webp").exists(),
                    "has_bgs_image": (_CARD_IMAGES_DIR / f"{dbf_id}_bgs.webp").exists(),
                    "hero_power_has_image": bool(hp_id and (_CARD_IMAGES_DIR / f"{hp_id}.webp").exists()),
                })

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
