"""Fix plain_text across all versions: re-generate from html_text with \n → "".

card_text: UPDATE each partition, strip HTML tags + remove \n per locale.
card_snapshot: UPDATE each partition, rebuild data.text.plain from data.text.html.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.infra.pg import connect, register_types
from src.infra.locale_text import LOCALES


def main():
    conn = connect()
    register_types(conn)
    cur = conn.cursor()

    cur.execute("SELECT id FROM version ORDER BY id")
    versions = [r[0] for r in cur.fetchall()]

    for version_id in versions:
        _fix_card_text(cur, conn, version_id)
        _fix_card_snapshot(cur, conn, version_id)

    conn.close()
    print("Done.")


def _fix_card_text(cur, conn, version_id):
    """Regenerate plain_text from html_text for one version partition."""
    loc_exprs = []
    for loc in LOCALES:
        loc_exprs.append(
            f"regexp_replace(replace((html_text).\"{loc}\", E'\\n', ''), '<[^>]+>', '', 'g')"
        )

    sql = (
        f"UPDATE card_text_v{version_id} "
        f"SET plain_text = ROW({', '.join(loc_exprs)})::locale_text"
    )

    cur.execute(sql)
    updated = cur.rowcount
    conn.commit()

    if updated > 0:
        print(f"  card_text v{version_id}: {updated} rows updated")


def _fix_card_snapshot(cur, conn, version_id):
    """Regenerate data.text.plain from data.text.html for one version partition."""
    cur.execute(
        f"SELECT version_id, m_id, data FROM card_snapshot WHERE version_id = {version_id} ORDER BY m_id"
    )
    rows = cur.fetchall()
    if not rows:
        return

    updates = []
    for _version_id, m_id, data_json in rows:
        data = data_json if isinstance(data_json, dict) else json.loads(data_json)
        text = data.get("text")
        if text is None:
            continue

        html = text.get("html_text", {})
        if not html:
            continue

        import re
        tag_re = re.compile(r"<[^>]+>")
        new_plain = {}
        for loc, val in html.items():
            if val:
                new_plain[loc] = tag_re.sub("", val.replace("\n", ""))
            else:
                new_plain[loc] = ""

        text["plain_text"] = new_plain
        data["text"] = text
        updates.append((version_id, m_id, json.dumps(data, ensure_ascii=False)))

    if updates:
        cur.executemany(
            "UPDATE card_snapshot SET data = %s::jsonb WHERE version_id = %s AND m_id = %s",
            [(d, v, m) for v, m, d in updates],
        )
        conn.commit()
        print(f"  card_snapshot v{version_id}: {len(updates)} rows updated")


if __name__ == "__main__":
    main()
