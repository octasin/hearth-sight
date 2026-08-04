import importlib
import re
import shutil
import sys
import traceback

import psycopg2
from psycopg2.extras import execute_values

from src.pipeline.card_text.renderer import build_text
from src.pipeline.card_text.renderer.common import _normalize_newlines
from src.infra.locale_text import LOCALES
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.paths import paths
from src.infra.pg import get_pg_connection_with_retry, register_types
from src.infra.version_check import get_current_version

from ._codegen import (
    renderer_git_init,
    renderer_git_snapshot,
    step_codegen,
)
from ._git import CARDTEXT_CS, git_check, git_clean
from ._report import generate_report


def run():
    logger = setup_logger("card_text")
    tracker = ErrorTracker(logger)
    force = "--force" in sys.argv

    # Compute version from game files (not PG)
    version_name, core_hash = get_current_version(tracker)

    conn = step_connect(tracker)
    version_id = step_get_version_id(conn, version_name, core_hash, tracker)
    step_check_card_asset_data(conn, version_id, tracker)

    # Register composite for reading locale_text columns from card_asset_data
    register_types(conn)

    # Check completeness for all paths — exits early if already rendered
    step_check_complete(conn, version_id, tracker, force=force)

    # Decompile check before rendering — detect C# changes
    cs_changed, cs_diff = step_decompile_check(version_name, core_hash, tracker)

    if cs_changed:
        # 1. Init renderer git (first run) + freeze baseline
        renderer_git_init(tracker)
        renderer_git_snapshot(version_name, tracker)

        # 2. Render baseline with current (pre-codegen) renderer
        tracker.info("Rendering baseline (pre-codegen)...")
        rows_before = _render_cards(conn, version_id, tracker)

        # 3. Run codegen
        ccb_output = step_codegen(tracker)

        # 4. Reload renderer to pick up codegen changes.
        importlib.reload(sys.modules["src.pipeline.card_text.renderer.common"])
        importlib.reload(sys.modules["src.pipeline.card_text.renderer.game_strings"])
        importlib.reload(sys.modules["src.pipeline.card_text.renderer.minion_type_ref"])
        importlib.reload(sys.modules["src.pipeline.card_text.renderer.bonus_effects"])
        importlib.reload(sys.modules["src.pipeline.card_text.renderer.builders"])
        importlib.reload(sys.modules["src.pipeline.card_text.renderer"])

        # 5. Render with new code
        tracker.info("Rendering post-codegen...")
        rows_after = _render_cards(conn, version_id, tracker)

        # 6. Render diff
        render_diff = _diff_results(rows_before, rows_after, tracker)

        # 7. Generate HTML report (side-by-side diffs generated inside)
        cs_repo = paths.root() / "artifacts" / "card_text_cs"
        py_repo = paths.root() / "src" / "pipeline" / "card_text" / "renderer"
        generate_report(render_diff, cs_repo, py_repo,
                        ccb_output, version_name, core_hash, tracker)

        # 8. Write final results to PG
        _write_rows(conn, version_id, rows_after, tracker)
    else:
        step_render(conn, version_id, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection ──────────────────────────────────────────────────────

def step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}",
                       "card_text 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
        cur.execute("""
            DO $$ BEGIN
                CREATE TYPE locale_text AS (
                    "enUS" TEXT, "deDE" TEXT, "esES" TEXT, "esMX" TEXT,
                    "frFR" TEXT, "itIT" TEXT, "jaJP" TEXT, "koKR" TEXT,
                    "plPL" TEXT, "ptBR" TEXT, "ruRU" TEXT, "thTH" TEXT,
                    "zhCN" TEXT, "zhTW" TEXT
                );
            EXCEPTION WHEN duplicate_object THEN NULL;
            END $$;
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS card_text (
                version_id         INTEGER NOT NULL,
                dbf_id             INTEGER NOT NULL,
                text_builder_type  INTEGER NOT NULL,
                raw_text           locale_text NOT NULL,
                html_text          locale_text NOT NULL,
                plain_text         locale_text NOT NULL,
                export_text        locale_text NOT NULL,
                PRIMARY KEY (version_id, dbf_id),
                FOREIGN KEY (version_id) REFERENCES version(id) ON DELETE CASCADE,
                FOREIGN KEY (version_id, dbf_id) REFERENCES card_asset_data(version_id, m_id) ON DELETE CASCADE
            ) PARTITION BY LIST (version_id)
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_card_text_plain_zhcn_trgm
            ON card_text USING gin (((plain_text).\"zhCN\") gin_trgm_ops)
        """)
        cur.execute("""
            CREATE INDEX IF NOT EXISTS idx_card_text_plain_enus_trgm
            ON card_text USING gin (((plain_text).\"enUS\") gin_trgm_ops)
        """)
    conn.commit()
    return conn


# ── Step 2: version lookup ─────────────────────────────────────────────────────

def step_get_version_id(conn, version_name, core_hash, tracker):
    """Look up version_id from PG by computed version_name + core_hash."""
    tracker.info("Looking up version_id in PG...")
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id FROM version WHERE version_name = %s AND core_hash = %s ORDER BY id DESC LIMIT 1",
            (version_name, core_hash),
        )
        row = cur.fetchone()
        if row is None:
            tracker.fatal(
                "No version row found — run version pipeline first",
                "card_text 失败",
                "version 表为空，请先运行 version 管道",
            )
        version_id = row[0]
        tracker.info(f"version_id = {version_id}")
        return version_id


# ── Step 3: verify card_asset_data has data ────────────────────────────────────

def step_check_card_asset_data(conn, version_id, tracker):
    tracker.info("Verifying card_asset_data...")
    with conn.cursor() as cur:
        # Verify required columns exist (schema is dynamic — might be missing)
        cur.execute("""
            SELECT column_name FROM information_schema.columns
            WHERE table_name = 'card_asset_data'
              AND column_name IN ('m_textinhand', 'm_cardtextbuildertype', 'm_noteminiguid')
        """)
        existing = {r[0] for r in cur.fetchall()}
        for col in ("m_textinhand", "m_cardtextbuildertype", "m_noteminiguid"):
            if col not in existing:
                tracker.fatal(
                    f"Required column '{col}' not found in card_asset_data — CARD asset schema has changed",
                    "card_text 失败",
                    f"card_asset_data 缺少必要列 '{col}'，CARD asset 结构异常",
                )

        cur.execute("SELECT COUNT(*) FROM card_asset_data WHERE version_id = %s",
                    (version_id,))
        count = cur.fetchone()[0]
        if count == 0:
            tracker.fatal(
                "card_asset_data has no data for this version",
                "card_text 失败",
                "card_asset_data 无同版本数据，请先运行 card_asset_data 管道",
            )
        tracker.info(f"card_asset_data has {count} rows")


# ── Step 4: integrity check ────────────────────────────────────────────────────

def step_check_complete(conn, version_id, tracker, force=False):
    tracker.info("Checking if already rendered...")
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM card_text WHERE version_id = %s", (version_id,))
        count = cur.fetchone()[0]
        if count > 0:
            if force:
                tracker.info(f"Skipping check ({count} existing rows) — running anyway")
            else:
                tracker.info(f"Already complete — {count} rows exist for version_id={version_id}")
                conn.close()
                tracker.summary_and_exit()


# ── Step 5: decompile check ────────────────────────────────────────────────────

def step_decompile_check(version_name, core_hash, tracker):
    """Extract builder .cs files from full_cs, git diff against baseline.
    Returns (cs_changed, cs_diff) — cs_diff is the card_text_cs diff string."""
    tracker.info("Decompile check: extracting builder .cs files...")

    full_cs = paths.root() / "artifacts" / "full_cs"
    if not full_cs.is_dir():
        tracker.error("full_cs directory not found — run full_cs pipeline first")
        return False, None

    factory = full_cs / "CardTextBuilderFactory.cs"
    if not factory.exists():
        tracker.error("CardTextBuilderFactory.cs not found in full_cs")
        return False, None

    # Parse builder class names from factory
    factory_text = factory.read_text(encoding="utf-8", errors="replace")
    builder_classes = set(re.findall(r"new\s+(\w+)", factory_text))
    tracker.info(f"Builder classes: {len(builder_classes)} found")
    tracker.logger.debug(f"Builder class list: {sorted(builder_classes)}")

    # Copy relevant .cs files
    files_to_copy = ["CardTextBuilderFactory.cs", "CardTextBuilder.cs"]
    files_to_copy.extend(f"{name}.cs" for name in sorted(builder_classes))

    CARDTEXT_CS.mkdir(parents=True, exist_ok=True)

    # Clean working tree before copying new files
    git_clean(tracker)

    copied = []
    for filename in files_to_copy:
        src = full_cs / filename
        if src.exists():
            shutil.copy2(src, CARDTEXT_CS / filename)
            copied.append(filename)
        else:
            tracker.info(f"  Not found in full_cs: {filename}")

    tracker.info(f"Copied {len(copied)} .cs files to {CARDTEXT_CS}")

    # Write version file
    (CARDTEXT_CS / "version").write_text(
        f"version_name: {version_name}\ncore_hash: {core_hash}\n",
        encoding="utf-8",
    )

    # Git operations
    return git_check(tracker, version_name)


# ── Step 7: render ─────────────────────────────────────────────────────────────

def _render_cards(conn, version_id, tracker):
    """Render all cards from card_asset_data columns, return list of rows."""
    tracker.info("Loading card data and tags...")

    with conn.cursor() as cur:
        # Read CARD fields from card_asset_data (not JSONB)
        cur.execute(
            """SELECT m_id, m_textinhand, m_cardtextbuildertype, m_noteminiguid
               FROM card_asset_data WHERE version_id = %s ORDER BY m_id""",
            (version_id,),
        )
        card_rows = cur.fetchall()

        cur.execute(
            "SELECT dbf_id, tag_id, value FROM card_tag WHERE version_id = %s",
            (version_id,),
        )
        tags_by_card = {}
        for dbf_id, tag_id, value in cur.fetchall():
            tags_by_card.setdefault(dbf_id, {})[str(tag_id)] = value

    total = len(card_rows)
    tracker.info(f"Rendering {total} cards...")

    rows = []
    for m_id, m_textinhand, m_cardtextbuildertype, m_noteminiguid in card_rows:
        card_dict = card_columns_to_dict(m_id, m_textinhand, m_cardtextbuildertype, m_noteminiguid)
        card_data = {"CARD": card_dict, "tags": tags_by_card.get(m_id, {})}
        _render_one(m_id, version_id, card_data, rows, tracker)

    return rows


def card_columns_to_dict(m_id, m_textinhand, m_cardtextbuildertype, m_noteminiguid):
    """Convert card_asset_data columns to the dict format expected by the renderer.

    locale_text composite columns are returned by psycopg2 as namedtuples
    (when register_composite is active).  We convert them to plain dicts.
    """
    return {
        "m_ID": m_id,
        "m_textInHand": m_textinhand._asdict() if m_textinhand is not None else {},
        "m_cardTextBuilderType": m_cardtextbuildertype or 0,
        "m_noteMiniGuid": m_noteminiguid or "",
    }


def step_render(conn, version_id, tracker):
    """Render all cards and write to PG."""
    rows = _render_cards(conn, version_id, tracker)
    _write_rows(conn, version_id, rows, tracker)


def _diff_results(rows_before, rows_after, tracker):
    """Compare before/after render results.

    Returns list of (dbf_id, locale, tb_type, raw_text, before_html, after_html)
    for changed rows.
    """
    before_map = {}
    for r in rows_before:
        html_by_loc = r[7]  # {locale: html_text} dict
        for loc, html_text in html_by_loc.items():
            before_map[(r[1], loc)] = html_text

    changed = []
    for r in rows_after:
        dbf_id, tb_type = r[1], r[2]
        html_by_loc = r[7]
        raw_by_loc = r[8]
        for loc, html_text in html_by_loc.items():
            before_text = before_map.get((dbf_id, loc), "")
            if before_text != html_text:
                changed.append((dbf_id, loc, tb_type, raw_by_loc.get(loc, ""),
                                before_text, html_text))

    n_cards = len({c[0] for c in changed})
    tracker.info(f"Render diff: {len(changed)} changes across {n_cards} cards")
    return changed


def _render_one(dbf_id, version_id, card_data, rows, tracker):
    card = card_data.get("CARD")
    if not isinstance(card, dict):
        tracker.error(f"Card {dbf_id}: missing CARD data")
        rows.append((version_id, dbf_id, 0, _empty_locale_text(), _empty_locale_text(),
                     _empty_locale_text(), _empty_locale_text(), {}, {}))
        return

    tb_type = card.get("m_cardTextBuilderType", 0)
    m_text = card.get("m_textInHand")
    if not isinstance(m_text, dict):
        tracker.error(f"Card {dbf_id}: missing m_textInHand")
        rows.append((version_id, dbf_id, tb_type, _empty_locale_text(), _empty_locale_text(),
                     _empty_locale_text(), _empty_locale_text(), {}, {}))
        return

    raw_by_loc = {}
    html_by_loc = {}
    plain_by_loc = {}
    export_by_loc = {}

    for loc in LOCALES:
        raw_text = m_text.get(loc, "")
        raw_by_loc[loc] = raw_text or ""

        if not raw_text:
            html_by_loc[loc] = ""
            plain_by_loc[loc] = ""
            export_by_loc[loc] = ""
            continue

        try:
            html_text = build_text(card_data, loc)
        except Exception:
            tracker.error(
                f"Card {dbf_id} locale={loc}: build_text() failed — "
                f"falling back to raw\n{traceback.format_exc()}"
            )
            html_text = raw_text

        html_by_loc[loc] = _normalize_newlines(html_text)
        plain_by_loc[loc] = _normalize_newlines(strip_html_tags(html_text), replacement="")
        export_by_loc[loc] = brace_escape(html_text)

    raw_lt = _locale_text_expr(raw_by_loc)
    html_lt = _locale_text_expr(html_by_loc)
    plain_lt = _locale_text_expr(plain_by_loc)
    export_lt = _locale_text_expr(export_by_loc)

    rows.append((version_id, dbf_id, tb_type, raw_lt, html_lt, plain_lt, export_lt,
                html_by_loc, raw_by_loc))


def _locale_text_expr(by_locale):
    """Build a 14-element tuple for locale_text composite adaptation."""
    return tuple(by_locale.get(loc, "") for loc in LOCALES)


def _empty_locale_text():
    """Return a 14-element empty tuple for locale_text."""
    return tuple("" for _ in LOCALES)


def _write_rows(conn, version_id, rows, tracker):
    tracker.info(f"Writing {len(rows)} rows...")

    try:
        with conn.cursor() as cur:
            cur.execute(
                f"CREATE TABLE IF NOT EXISTS card_text_v{version_id} "
                f"PARTITION OF card_text FOR VALUES IN ({version_id})"
            )
            cur.execute("DELETE FROM card_text WHERE version_id = %s", (version_id,))
            if rows:
                insert_rows = [(r[0], r[1], r[2], r[3], r[4], r[5], r[6]) for r in rows]
                execute_values(cur,
                    "INSERT INTO card_text (version_id, dbf_id, text_builder_type, "
                    "raw_text, html_text, plain_text, export_text) VALUES %s",
                    insert_rows)
        conn.commit()
        tracker.info(f"Wrote {len(rows)} rows")
    except Exception:
        conn.rollback()
        raise


# ── Helpers ────────────────────────────────────────────────────────────────────

def strip_html_tags(text):
    return re.sub(r"<[^>]+>", "", text)


def brace_escape(text):
    """Escape named braces for AlphaTool: {「某张牌」} → {{「某张牌」}} but {0}/{1} unchanged."""
    return re.sub(r"\{([^0-9}][^}]*)\}", r"{{\1}}", text)
