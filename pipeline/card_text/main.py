import importlib
import re
import shutil
import sys
import traceback

import psycopg2
from psycopg2.extras import execute_values

from src.pipeline.card_text.renderer import build_text
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.paths import paths
from src.infra.pg import get_pg_connection_with_retry
from src.infra.version_check import get_current_version

from ._codegen import (
    renderer_git_diff,
    renderer_git_init,
    renderer_git_snapshot,
    step_codegen,
)
from src.pipeline.card_raw._clean import LOCALES, build_locale_text, _pg_escape

from ._git import CARDTEXT_CS, git_check, git_clean
from ._report import generate_report


def run():
    logger = setup_logger("card_text")
    tracker = ErrorTracker(logger)

    # Compute version from game files (not PG)
    version_name, core_hash = get_current_version(tracker)

    conn = step_connect(tracker)
    version_id = step_get_version_id(conn, version_name, core_hash, tracker)
    step_check_card_raw(conn, version_id, tracker)

    # Decompile check before rendering — detect C# changes
    cs_changed = step_decompile_check(version_name, core_hash, tracker)

    if cs_changed:
        # 1. Init renderer git (first run) + freeze baseline
        renderer_git_init(tracker)
        renderer_git_snapshot(version_name, tracker)

        # 2. Render baseline with current (pre-codegen) renderer
        tracker.info("Rendering baseline (pre-codegen)...")
        rows_before = _render_cards(conn, version_id, tracker)

        # 3. Run codegen
        step_codegen(tracker)

        # 4. Reload renderer to pick up codegen changes.
        # IMPORTANT: leaf modules first, __init__ last. If builders imports from
        # common.py at module level, reloading common after builders would leave
        # builders holding stale references to the old common module.
        importlib.reload(sys.modules["src.pipeline.card_text.renderer.common"])
        importlib.reload(sys.modules["src.pipeline.card_text.renderer.game_strings"])
        importlib.reload(sys.modules["src.pipeline.card_text.renderer.minion_type_ref"])
        importlib.reload(sys.modules["src.pipeline.card_text.renderer.bonus_effects"])
        importlib.reload(sys.modules["src.pipeline.card_text.renderer.builders"])
        importlib.reload(sys.modules["src.pipeline.card_text.renderer"])

        # 5. Render with new code
        tracker.info("Rendering post-codegen...")
        rows_after = _render_cards(conn, version_id, tracker)

        # 6. Source diff (renderer git) + render diff
        source_stat, source_diff = renderer_git_diff(tracker)
        render_diff = _diff_results(rows_before, rows_after, tracker)

        # 7. Generate HTML report
        generate_report(render_diff, source_stat, source_diff,
                        version_name, core_hash, tracker)

        # 8. Write final results to PG
        _write_rows(conn, version_id, rows_after, tracker)
    else:
        step_check_complete(conn, version_id, tracker)
        step_render(conn, version_id, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection ──────────────────────────────────────────────────────

def step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}", "card_text 失败", f"PG 连接失败: {e}")

    with conn.cursor() as cur:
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
                FOREIGN KEY (version_id, dbf_id) REFERENCES card_raw(version_id, dbf_id) ON DELETE CASCADE
            )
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
                "No version row found — run version pipeline first", "card_text 失败",
                "version 表为空，请先运行 version 管道",
            )
        version_id = row[0]
        tracker.info(f"version_id = {version_id}")
        return version_id


# ── Step 3: verify card_raw has data ───────────────────────────────────────────

def step_check_card_raw(conn, version_id, tracker):
    tracker.info("Verifying card_raw data...")
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM card_raw WHERE version_id = %s", (version_id,))
        count = cur.fetchone()[0]
        if count == 0:
            tracker.fatal(
                "card_raw has no data for this version", "card_text 失败",
                "card_raw 无同版本数据，请先运行 card_raw 管道",
            )
        tracker.info(f"card_raw has {count} rows")


# ── Step 4: integrity check ────────────────────────────────────────────────────

def step_check_complete(conn, version_id, tracker):
    tracker.info("Checking if already rendered...")
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM card_text WHERE version_id = %s", (version_id,))
        count = cur.fetchone()[0]
        if count > 0:
            tracker.info(f"Already complete — {count} rows exist for version_id={version_id}")
            conn.close()
            tracker.summary_and_exit()


# ── Step 5: decompile check ────────────────────────────────────────────────────

def step_decompile_check(version_name, core_hash, tracker):
    """Extract builder .cs files from full_cs, git diff against baseline.
    Returns True if .cs files changed (renderer may need updating)."""
    tracker.info("Decompile check: extracting builder .cs files...")

    full_cs = paths.root() / "artifacts" / "full_cs"
    if not full_cs.is_dir():
        tracker.error("full_cs directory not found — run full_cs pipeline first")
        return False

    factory = full_cs / "CardTextBuilderFactory.cs"
    if not factory.exists():
        tracker.error("CardTextBuilderFactory.cs not found in full_cs")
        return False

    # Parse builder class names from factory
    factory_text = factory.read_text(encoding="utf-8", errors="replace")
    builder_classes = set(re.findall(r"new\s+(\w+)", factory_text))
    tracker.info(f"Builder classes: {sorted(builder_classes)}")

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
    """Render all cards, return list of rows (without writing to PG)."""
    tracker.info("Loading card data and tags...")

    with conn.cursor() as cur:
        cur.execute(
            "SELECT dbf_id, data FROM card_raw WHERE version_id = %s ORDER BY dbf_id",
            (version_id,),
        )
        cards = cur.fetchall()

        cur.execute(
            "SELECT dbf_id, tag_id, tag_value FROM card_tag WHERE version_id = %s",
            (version_id,),
        )
        tags_by_card = {}
        for dbf_id, tag_id, tag_value in cur.fetchall():
            tags_by_card.setdefault(dbf_id, {})[str(tag_id)] = tag_value

    total = len(cards)
    tracker.info(f"Rendering {len(cards)} cards = {total} rows...")

    rows = []
    for dbf_id, data in cards:
        card_data = {"CARD": data, "tags": tags_by_card.get(dbf_id, {})}
        _render_one(dbf_id, version_id, card_data, rows, tracker)

    return rows


def step_render(conn, version_id, tracker):
    """Render all cards and write to PG."""
    rows = _render_cards(conn, version_id, tracker)
    _write_rows(conn, version_id, rows, tracker)


def _diff_results(rows_before, rows_after, tracker):
    """Compare before/after render results.

    Returns list of (dbf_id, locale, tb_type, raw_text, before_html, after_html)
    for changed rows.
    """
    # Build lookup: (dbf_id, locale) → html_text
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
                changed.append((dbf_id, loc, tb_type, raw_by_loc.get(loc, ""), before_text, html_text))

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

        html_by_loc[loc] = html_text
        plain_by_loc[loc] = strip_html_tags(html_text)
        export_by_loc[loc] = brace_escape(html_text)

    raw_lt = _locale_text_expr(raw_by_loc)
    html_lt = _locale_text_expr(html_by_loc)
    plain_lt = _locale_text_expr(plain_by_loc)
    export_lt = _locale_text_expr(export_by_loc)

    rows.append((version_id, dbf_id, tb_type, raw_lt, html_lt, plain_lt, export_lt, html_by_loc, raw_by_loc))


def _locale_text_expr(by_locale):
    """Build ROW(...)::locale_text SQL expression from a {locale: text} dict."""
    return build_locale_text(lambda loc: by_locale.get(loc, ""))


def _empty_locale_text():
    """Return SQL expression for an all-empty locale_text."""
    return "ROW('','','','','','','','','','','','','','')::locale_text"


def _write_rows(conn, version_id, rows, tracker):
    tracker.info(f"Writing {len(rows)} rows...")

    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM card_text WHERE version_id = %s", (version_id,))
            if rows:
                value_lines = []
                for r in rows:
                    value_lines.append(
                        f"({r[0]},{r[1]},{r[2]},{r[3]},{r[4]},{r[5]},{r[6]})"
                    )
                sql = (
                    "INSERT INTO card_text (version_id, dbf_id, text_builder_type, "
                    "raw_text, html_text, plain_text, export_text) VALUES "
                    + ",".join(value_lines)
                )
                cur.execute(sql)
        conn.commit()
        tracker.info(f"Wrote {len(rows)} rows")
    except Exception:
        conn.rollback()
        raise


# ── Helpers ────────────────────────────────────────────────────────────────────

def strip_html_tags(text):
    return re.sub(r"<[^>]+>", "", text)


def brace_escape(text):
    """Escape named braces for AlphaTool: {某张牌} → {{某张牌}} but {0}/{1} unchanged."""
    return re.sub(r"\{([^0-9}][^}]*)\}", r"{{\1}}", text)
