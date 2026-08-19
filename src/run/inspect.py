"""Dump card data for AI inspection.

Usage:
    python -m src.run.inspect [--builder TYPE] [start] [count]

Outputs JSON with dbf_id, builder_type, raw text (all locales), tags, and cardID.
Default: first 100 cards. Use --builder N to filter by builder type.
"""

import argparse
import json

from src.infra.locale_text import LOCALES
from src.infra.pg import get_pg_connection_with_retry, register_types
from src.infra.logging import setup_logger


def main():
    logger = setup_logger("inspect")
    conn = get_pg_connection_with_retry(logger)
    register_types(conn)  # register locale_text composite for proper tuple decoding

    parser = argparse.ArgumentParser(description="Dump card data for AI inspection")
    parser.add_argument("start", type=int, nargs="?", default=0,
                        help="Starting offset (default: 0)")
    parser.add_argument("count", type=int, nargs="?", default=100,
                        help="Number of cards (default: 100)")
    parser.add_argument("--builder", type=int, default=None, dest="builder_filter",
                        help="Filter by card text builder type")
    parsed = parser.parse_args()

    start = parsed.start
    count = parsed.count
    builder_filter = parsed.builder_filter

    cur = conn.cursor()

    # Get version_id
    cur.execute("SELECT id FROM version ORDER BY id DESC LIMIT 1")
    vid = cur.fetchone()[0]

    # Query cards
    cols = "m_id, m_textinhand, m_cardtextbuildertype, m_noteminiguid"
    tbl = "card_asset_data"
    if builder_filter is not None:
        cur.execute(
            f"SELECT {cols} FROM {tbl} WHERE version_id = %s "
            f"AND m_cardtextbuildertype = %s "
            f"ORDER BY m_id OFFSET %s LIMIT %s",
            (vid, builder_filter, start, count),
        )
    else:
        cur.execute(
            f"SELECT {cols} FROM {tbl} WHERE version_id = %s "
            f"ORDER BY m_id OFFSET %s LIMIT %s",
            (vid, start, count),
        )

    cards = {}
    for m_id, m_textinhand, tb_type, guid in cur.fetchall():
        cards[m_id] = {
            "builder_type": tb_type or 0,
            "cardID": guid or "",
            "text": {
                loc: (m_textinhand[LOCALES.index(loc)] if m_textinhand else "")
                for loc in LOCALES
            },
            "tags": {},
        }

    if not cards:
        print(json.dumps({"error": "no cards found"}, ensure_ascii=False))
        conn.close()
        return

    # Load tags
    dbf_ids = list(cards.keys())
    cur.execute(
        "SELECT dbf_id, tag_id, origin_value, value, ref_value, is_power_keyword, is_reference "
        "FROM card_tag WHERE version_id = %s AND dbf_id = ANY(%s) "
        "ORDER BY dbf_id, tag_id",
        (vid, dbf_ids),
    )
    for dbf_id, tag_id, origin, val, ref_val, is_pk, is_ref in cur.fetchall():
        tag_info = str(val)
        if is_pk or is_ref:
            flags = []
            if is_pk:
                flags.append("pk")
            if is_ref:
                flags.append("ref")
            tag_info = f"{val}|{'|'.join(flags)}"
        if origin != val:
            tag_info += f" [origin={origin}]"
        if ref_val is not None:
            tag_info += f" ref={ref_val}"
        cards[dbf_id]["tags"][str(tag_id)] = tag_info

    conn.close()

    output = {
        "version_id": vid,
        "start": start,
        "count": count,
        "builder_filter": builder_filter,
        "cards": {str(k): v for k, v in cards.items()},
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
