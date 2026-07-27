"""card_snapshot pipeline — build JSONB archive from card_asset_data + card_set + card_tag + card_text.

Runs after card_text (last PG-writing step). Produces card_snapshot table:
(version_id, m_id, data JSONB) PARTITION BY LIST (version_id).

data = {"card": {...}, "tags": {"tag_id": value, ...}, "text": {...}, "set_id": int | null}
"""

import json as _json

import psycopg2
from psycopg2.extras import execute_values

from src.infra.locale_text import LOCALES
from src.infra.logging import setup_logger, ErrorTracker
from src.infra.pg import get_pg_connection_with_retry, register_types


def run():
    logger = setup_logger("card_snapshot")
    tracker = ErrorTracker(logger)

    conn = step_connect(tracker)
    version_id = step_get_version(conn, tracker)
    step_check_complete(conn, version_id, tracker)
    step_ensure_partition(conn, version_id, tracker)

    cad_rows, cad_colnames = step_read_cad(conn, version_id, tracker)
    set_by_card = step_read_set(conn, version_id, cad_rows, cad_colnames, tracker)
    tags_by_card = step_read_tags(conn, version_id, cad_rows, cad_colnames, tracker)
    text_by_card = step_read_text(conn, version_id, tracker)
    step_write(conn, version_id, cad_rows, cad_colnames, set_by_card, tags_by_card, text_by_card, tracker)

    conn.close()
    tracker.summary_and_exit()


# ── Step 1: PG connection ──────────────────────────────────────────────────────────

def step_connect(tracker):
    tracker.info("Connecting to PostgreSQL...")
    try:
        conn = get_pg_connection_with_retry(tracker.logger)
    except (psycopg2.Error, RuntimeError) as e:
        tracker.fatal(f"PG connection failed: {e}",
                       "card_snapshot 失败", f"PG 连接失败: {e}")

    register_types(conn)

    with conn.cursor() as cur:
        cur.execute("""
            CREATE TABLE IF NOT EXISTS card_snapshot (
                version_id   INTEGER NOT NULL,
                m_id         INTEGER NOT NULL,
                data         JSONB NOT NULL,
                PRIMARY KEY (version_id, m_id)
            ) PARTITION BY LIST (version_id)
        """)
    conn.commit()
    return conn


# ── Step 2: version lookup ────────────────────────────────────────────────────────

def step_get_version(conn, tracker):
    tracker.info("Looking up latest version...")
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM version ORDER BY id DESC LIMIT 1")
        row = cur.fetchone()
        if row is None:
            tracker.fatal(
                "No version row found — run version pipeline first",
                "card_snapshot 失败",
                "version 表为空，请先运行 version 管道",
            )
        version_id = row[0]
        tracker.info(f"version_id = {version_id}")
        return version_id


# ── Step 3: integrity check ───────────────────────────────────────────────────────

def step_check_complete(conn, version_id, tracker):
    tracker.info("Checking if already imported...")
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM card_snapshot WHERE version_id = %s", (version_id,))
        count = cur.fetchone()[0]
        if count > 0:
            tracker.info(f"Already complete — {count} rows exist for version_id={version_id}")
            conn.close()
            tracker.summary_and_exit()


# ── Step 4: ensure partition ──────────────────────────────────────────────────────

def step_ensure_partition(conn, version_id, tracker):
    tracker.info(f"Ensuring partition card_snapshot_v{version_id} exists...")
    with conn.cursor() as cur:
        cur.execute(
            f"CREATE TABLE IF NOT EXISTS card_snapshot_v{version_id} "
            f"PARTITION OF card_snapshot FOR VALUES IN ({version_id})"
        )
    conn.commit()


# ── Step 5: read card_asset_data ──────────────────────────────────────────────────

def step_read_cad(conn, version_id, tracker):
    tracker.info("Reading card_asset_data...")
    with conn.cursor() as cur:
        cur.execute(
            "SELECT * FROM card_asset_data WHERE version_id = %s ORDER BY m_id",
            (version_id,),
        )
        rows = cur.fetchall()
        if not rows:
            tracker.fatal(
                "No card_asset_data rows — run card_asset_data pipeline first",
                "card_snapshot 失败",
                f"card_asset_data 表无 version_id={version_id} 的数据",
            )
        colnames = [d[0] for d in cur.description]
        tracker.info(f"Read {len(rows)} card_asset_data rows ({len(colnames)} columns)")
        return rows, colnames


# ── Step 5b: read card_set ───────────────────────────────────────────────────────

def step_read_set(conn, version_id, cad_rows, cad_colnames, tracker):
    tracker.info("Reading card_set...")
    m_id_idx = cad_colnames.index("m_id")
    valid_m_ids = {row[m_id_idx] for row in cad_rows}

    with conn.cursor() as cur:
        cur.execute(
            "SELECT dbf_id, set_id FROM card_set WHERE version_id = %s",
            (version_id,),
        )
        rows = cur.fetchall()

    if not rows:
        tracker.warn(f"No card_set rows for version_id={version_id} — all cards get set_id=null")

    set_by_card = {dbf_id: set_id for dbf_id, set_id in rows if dbf_id in valid_m_ids}
    tracker.info(f"Read {len(rows)} set rows → {len(set_by_card)} cards with set_id")
    return set_by_card


# ── Step 6: read card_tag ─────────────────────────────────────────────────────────

def step_read_tags(conn, version_id, cad_rows, cad_colnames, tracker):
    tracker.info("Reading card_tag...")
    m_id_idx = cad_colnames.index("m_id")
    valid_m_ids = {row[m_id_idx] for row in cad_rows}

    with conn.cursor() as cur:
        cur.execute(
            "SELECT dbf_id, tag_id, value FROM card_tag WHERE version_id = %s ORDER BY dbf_id, tag_id",
            (version_id,),
        )
        tag_rows = cur.fetchall()
        if not tag_rows:
            tracker.fatal(
                "No card_tag rows — run card_tag pipeline first",
                "card_snapshot 失败",
                f"card_tag 表无 version_id={version_id} 的数据",
            )

    tags_by_card: dict[int, dict[str, int]] = {}
    for dbf_id, tag_id, value in tag_rows:
        if dbf_id in valid_m_ids:
            tags_by_card.setdefault(dbf_id, {})[str(tag_id)] = int(value)

    tracker.info(f"Read {len(tag_rows)} tag rows → {len(tags_by_card)} cards with tags")
    return tags_by_card


# ── Step 7: read card_text ────────────────────────────────────────────────────────

def step_read_text(conn, version_id, tracker):
    tracker.info("Reading card_text...")
    with conn.cursor() as cur:
        cur.execute(
            "SELECT dbf_id, text_builder_type, raw_text, html_text, plain_text, export_text "
            "FROM card_text WHERE version_id = %s",
            (version_id,),
        )
        rows = cur.fetchall()
        if not rows:
            tracker.fatal(
                "No card_text rows — run card_text pipeline first",
                "card_snapshot 失败",
                f"card_text 表无 version_id={version_id} 的数据",
            )

    text_by_card = {}
    for dbf_id, bt, raw, html, plain, export in rows:
        text_by_card[dbf_id] = {
            "text_builder_type": bt,
            "raw_text": _lc_to_dict(raw),
            "html_text": _lc_to_dict(html),
            "plain_text": _lc_to_dict(plain),
            "export_text": _lc_to_dict(export),
        }

    tracker.info(f"Read {len(rows)} text rows")
    return text_by_card


# ── Step 8: build & write ─────────────────────────────────────────────────────────

def step_write(conn, version_id, cad_rows, cad_colnames, set_by_card, tags_by_card, text_by_card, tracker):
    tracker.info(f"Building snapshot for {len(cad_rows)} cards...")
    m_id_idx = cad_colnames.index("m_id")

    snapshots = []
    for row in cad_rows:
        m_id = row[m_id_idx]
        card_dict = {}
        for i, colname in enumerate(cad_colnames):
            if colname == "version_id":
                continue
            val = row[i]
            if hasattr(val, "_fields"):
                card_dict[colname] = dict(zip(LOCALES, val))
            elif val is not None:
                card_dict[colname] = val

        snap_data = {
            "card": card_dict,
            "tags": tags_by_card.get(m_id, {}),
            "text": text_by_card.get(m_id),
            "set_id": set_by_card.get(m_id),
        }
        snapshots.append((version_id, m_id, _json.dumps(snap_data, ensure_ascii=False)))

    try:
        with conn.cursor() as cur:
            execute_values(
                cur,
                "INSERT INTO card_snapshot (version_id, m_id, data) VALUES %s ON CONFLICT DO NOTHING",
                snapshots,
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    tracker.info(f"Wrote {len(snapshots)} snapshot rows")


# ── helpers ───────────────────────────────────────────────────────────────────────

def _lc_to_dict(val):
    if val is None:
        return {}
    if hasattr(val, "_fields"):
        return dict(zip(LOCALES, val))
    return val
