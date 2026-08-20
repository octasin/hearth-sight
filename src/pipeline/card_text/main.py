import importlib
import re
import shutil
import sys
import traceback

import psycopg2
from psycopg2.extras import execute_values

from src.pipeline.card_text.renderer import build_text
from src.pipeline.card_text.renderer.common import _normalize_newlines, strip_layout_markers
from src.infra.locale_text import LOCALES
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.paths import paths
from src.infra.pg import get_pg_connection_with_retry, register_types
from src.infra.version_check import get_current_version

from .freshness import (
    advance_baseline,
    coverage_confirmed_for,
    ensure_baseline,
    load_coverage,
    pending_changes,
    refresh_cs,
    write_pending_manifest,
    write_version_file,
)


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

    # ── Port freshness gate — BEFORE the idempotent skip ─────────────────────
    # Existing rows must never bypass the port-debt check: stale-port rows with
    # a "complete" exit would send wrong text downstream to card_image.
    refresh_cs(tracker)
    write_version_file(version_name, core_hash)
    ensure_baseline(version_name, tracker)
    has_pending, changed = pending_changes()
    if has_pending:
        coverage = load_coverage()
        if coverage_confirmed_for(coverage, version_name, core_hash):
            advance_baseline(version_name, core_hash)
            tracker.info(
                f"Port confirmed for {version_name} — baseline advanced "
                f"({len(changed)} changed builder files)"
            )
        else:
            manifest = write_pending_manifest(version_name, core_hash, changed, coverage)
            pending_for = coverage.get("metadata", {}).get("ported_for_version", "(空)")
            tracker.fatal(
                "C# builder 变更未移植确认 — fail-closed。\n"
                f"  变更文件: {', '.join(changed)}\n"
                f"  registry 确认位: {pending_for}\n"
                f"  欠账清单: {manifest}\n"
                "人工移植后更新 config/builder_coverage.toml 的 ported_for_version 再运行。",
                "card_text 失败", "C# builder 变更未移植——请先完成人工移植",
            )

    # Check completeness for all paths — exits early if already rendered
    step_check_complete(conn, version_id, tracker, force=force)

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

        html_by_loc[loc] = _normalize_newlines(strip_layout_markers(html_text))
        plain_by_loc[loc] = _normalize_newlines(
            strip_html_tags(strip_layout_markers(html_text)), replacement="")
        export_by_loc[loc] = brace_escape(html_text)  # 保留 [x][b][d]/_：注入引擎后正常消费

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
