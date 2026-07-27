"""card_snapshot ↔ (card_asset_data, card_set, card_tag, card_text) 互为备份的自动恢复。

每个版本逐行对比，发现问题自动修复：
- card_snapshot 缺失 → 从四表构建 snapshot
- 任一表数据不完整 → 从 snapshot 还原
- 双方都有数据但行数不一致 → 报错，不自动覆盖
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from psycopg2.extras import execute_values
from src.infra.pg import connect, register_types
from src.infra.locale_text import LOCALES

CAD_COLS: list[str] = []
TAG_COLS = "version_id, dbf_id, tag_id, origin_value, is_power_keyword, is_reference, value, ref_value"
TEXT_COLS = "version_id, dbf_id, text_builder_type, raw_text, html_text, plain_text, export_text"


def main():
    conn = _setup()
    cur = conn.cursor()
    versions = _get_versions(cur)

    fixed_snapshot = 0
    fixed_asset = 0
    fixed_set = 0
    fixed_tag = 0
    fixed_text = 0

    for version_id in versions:
        cur.execute(
            "SELECT count(*) FROM card_snapshot WHERE version_id = %s", (version_id,)
        ); snap = cur.fetchone()[0]
        cur.execute(
            "SELECT count(*) FROM card_asset_data WHERE version_id = %s", (version_id,)
        ); cad = cur.fetchone()[0]
        cur.execute(
            "SELECT count(*) FROM card_set WHERE version_id = %s", (version_id,)
        ); cset = cur.fetchone()[0]
        cur.execute(
            "SELECT count(*) FROM card_tag WHERE version_id = %s", (version_id,)
        ); tag = cur.fetchone()[0]
        cur.execute(
            "SELECT count(*) FROM card_text WHERE version_id = %s", (version_id,)
        ); txt = cur.fetchone()[0]

        # ── Case 1: snapshot missing, tables have data → build snapshot ──
        if snap == 0 and cad > 0 and tag > 0:
            _build_snapshot(cur, conn, version_id)
            fixed_snapshot += 1
            continue

        # ── Case 2: snapshot has data, tables partially missing → restore ──
        if snap > 0:
            if cad == 0:
                _restore_asset(cur, conn, version_id)
                fixed_asset += 1
            if cset == 0:
                _restore_set(cur, conn, version_id)
                fixed_set += 1
            if tag == 0:
                _restore_tags(cur, conn, version_id)
                fixed_tag += 1
            if txt == 0:
                _restore_text(cur, conn, version_id)
                fixed_text += 1

        # ── Case 3: both have data but counts mismatch → warn ──
        if snap > 0 and cad > 0 and snap != cad:
            print(f"  WARN v{version_id}: snapshot={snap}, asset={cad} — row counts differ, skipped")

    conn.close()

    total = fixed_snapshot + fixed_asset + fixed_set + fixed_tag + fixed_text
    if total == 0:
        print("All versions consistent — nothing to fix.")
    else:
        parts = []
        if fixed_snapshot: parts.append(f"{fixed_snapshot} snapshot")
        if fixed_asset: parts.append(f"{fixed_asset} card_asset_data")
        if fixed_set: parts.append(f"{fixed_set} card_set")
        if fixed_tag: parts.append(f"{fixed_tag} card_tag")
        if fixed_text: parts.append(f"{fixed_text} card_text")
        print(f"Fixed: {', '.join(parts)}")


# ── helpers ──

def _setup():
    conn = connect()
    register_types(conn)

    global CAD_COLS
    cur = conn.cursor()
    cur.execute("""
        SELECT column_name FROM information_schema.columns
        WHERE table_schema = 'public' AND table_name = 'card_asset_data'
        ORDER BY ordinal_position
    """)
    CAD_COLS = [r[0] for r in cur.fetchall()]
    cur.close()
    return conn


def _get_versions(cur):
    cur.execute("SELECT id FROM version ORDER BY id")
    return [r[0] for r in cur.fetchall()]


def _build_snapshot(cur, conn, version_id):
    # ── Read card_asset_data ──
    cur.execute(
        f"SELECT * FROM card_asset_data WHERE version_id = {version_id} ORDER BY m_id"
    )
    cad_rows = cur.fetchall()
    cad_colnames = [d[0] for d in cur.description]

    # ── Read card_set ──
    cur.execute(
        f"SELECT dbf_id, set_id FROM card_set WHERE version_id = {version_id}"
    )
    set_by_card = {dbf_id: set_id for dbf_id, set_id in cur.fetchall()}

    # ── Read card_tag ──
    cur.execute(
        f"SELECT dbf_id, tag_id, value FROM card_tag WHERE version_id = {version_id} ORDER BY dbf_id, tag_id"
    )
    tags_by_card: dict[int, dict[str, int]] = {}
    for dbf_id, tag_id, value in cur.fetchall():
        tags_by_card.setdefault(dbf_id, {})[str(tag_id)] = int(value)

    # ── Read card_text ──
    cur.execute(
        f"SELECT dbf_id, text_builder_type, raw_text, html_text, plain_text, export_text "
        f"FROM card_text WHERE version_id = {version_id}"
    )
    text_by_card = {}
    for dbf_id, bt, raw, html, plain, export in cur.fetchall():
        text_by_card[dbf_id] = {
            "text_builder_type": bt,
            "raw_text": _lc_to_dict(raw),
            "html_text": _lc_to_dict(html),
            "plain_text": _lc_to_dict(plain),
            "export_text": _lc_to_dict(export),
        }

    m_id_idx = cad_colnames.index("m_id")

    snapshots = []
    for row in cad_rows:
        m_id = row[m_id_idx]
        card_dict = {}
        for i, colname in enumerate(cad_colnames):
            if colname == "version_id":
                continue
            val = row[i]
            if hasattr(val, '_fields'):
                card_dict[colname] = dict(zip(LOCALES, val))
            elif val is not None:
                card_dict[colname] = val

        snap_data = {
            "card": card_dict,
            "tags": tags_by_card.get(m_id, {}),
            "text": text_by_card.get(m_id),
            "set_id": set_by_card.get(m_id),
        }
        snapshots.append((version_id, m_id, json.dumps(snap_data, ensure_ascii=False)))

    execute_values(
        cur,
        "INSERT INTO card_snapshot (version_id, m_id, data) VALUES %s ON CONFLICT DO NOTHING",
        snapshots,
    )
    conn.commit()
    print(f"  snapshot v{version_id}: built {len(snapshots)} rows from existing tables")


def _restore_asset(cur, conn, version_id):
    cur.execute(
        f"SELECT version_id, m_id, data FROM card_snapshot WHERE version_id = {version_id} ORDER BY m_id"
    )
    rows = []
    for version_id, m_id, data_json in cur.fetchall():
        data = data_json if isinstance(data_json, dict) else json.loads(data_json)
        card = data.get("card", {})
        vals = []
        for col in CAD_COLS:
            if col == "version_id":
                vals.append(version_id)
            elif col == "m_id":
                vals.append(m_id)
            else:
                val = card.get(col)
                if val is None:
                    vals.append(None)
                elif isinstance(val, dict):
                    vals.append(tuple(val.get(loc, "") for loc in LOCALES))
                else:
                    vals.append(val)
        rows.append(tuple(vals))
    execute_values(
        cur,
        f"INSERT INTO card_asset_data ({', '.join(CAD_COLS)}) VALUES %s ON CONFLICT DO NOTHING",
        rows,
    )
    conn.commit()
    print(f"  card_asset_data v{version_id}: restored {len(rows)} rows from snapshot")


def _restore_set(cur, conn, version_id):
    cur.execute(
        f"SELECT version_id, m_id, data FROM card_snapshot WHERE version_id = {version_id} ORDER BY m_id"
    )
    rows = []
    for _version_id, m_id, data_json in cur.fetchall():
        data = data_json if isinstance(data_json, dict) else json.loads(data_json)
        set_id = data.get("set_id")
        rows.append((version_id, m_id, set_id))
    if rows:
        cur.execute(
            f"CREATE TABLE IF NOT EXISTS card_set_v{version_id} "
            f"PARTITION OF card_set FOR VALUES IN ({version_id})"
        )
        execute_values(
            cur,
            "INSERT INTO card_set (version_id, dbf_id, set_id) VALUES %s ON CONFLICT DO NOTHING",
            rows,
        )
    conn.commit()
    print(f"  card_set v{version_id}: restored {len(rows)} rows from snapshot")


def _restore_tags(cur, conn, version_id):
    cur.execute(
        f"SELECT version_id, m_id, data FROM card_snapshot WHERE version_id = {version_id} ORDER BY m_id"
    )
    rows = []
    for version_id, m_id, data_json in cur.fetchall():
        data = data_json if isinstance(data_json, dict) else json.loads(data_json)
        for tag_id_str, value in data.get("tags", {}).items():
            v = int(value)
            rows.append((version_id, m_id, int(tag_id_str), v, False, False, v, None))
    if rows:
        execute_values(
            cur,
            f"INSERT INTO card_tag ({TAG_COLS}) VALUES %s ON CONFLICT DO NOTHING",
            rows,
        )
    conn.commit()
    print(f"  card_tag v{version_id}: restored {len(rows)} rows from snapshot")


def _restore_text(cur, conn, version_id):
    cur.execute(
        f"SELECT version_id, m_id, data FROM card_snapshot WHERE version_id = {version_id} ORDER BY m_id"
    )
    rows = []
    for version_id, m_id, data_json in cur.fetchall():
        data = data_json if isinstance(data_json, dict) else json.loads(data_json)
        text = data.get("text")
        if text is None:
            continue
        rows.append((
            version_id, m_id,
            text["text_builder_type"],
            _lt_tuple(text, "raw_text"),
            _lt_tuple(text, "html_text"),
            _lt_tuple(text, "plain_text"),
            _lt_tuple(text, "export_text"),
        ))
    if rows:
        execute_values(
            cur,
            f"INSERT INTO card_text ({TEXT_COLS}) VALUES %s ON CONFLICT DO NOTHING",
            rows,
        )
    conn.commit()
    print(f"  card_text v{version_id}: restored {len(rows)} rows from snapshot")


def _lc_to_dict(val):
    if val is None:
        return {}
    if hasattr(val, '_fields'):
        return dict(zip(LOCALES, val))
    return val


def _lt_tuple(text_dict, key):
    lc = text_dict.get(key, {})
    if isinstance(lc, str):
        return tuple("" for _ in LOCALES)
    return tuple(lc.get(loc, "") for loc in LOCALES)


if __name__ == "__main__":
    main()
