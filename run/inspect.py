"""Dump card data for AI inspection.

Usage:
    python -m src.run.inspect [start] [count]

Outputs JSON with dbf_id, builder_type, raw text (all locales), tags, and cardID.
Default: first 100 cards. Use --builder N to filter by builder type.
"""

import json
import sys

from src.infra.pg import get_pg_connection_with_retry
from src.infra.logging import setup_logger


def main():
    logger = setup_logger("inspect")
    conn = get_pg_connection_with_retry(logger)

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    start = int(args[0]) if len(args) >= 1 else 0
    count = int(args[1]) if len(args) >= 2 else 100
    builder_filter = None
    argv_iter = iter(sys.argv[1:])
    for a in argv_iter:
        if a.startswith("--builder="):
            builder_filter = int(a.split("=", 1)[1])
        elif a == "--builder":
            try:
                builder_filter = int(next(argv_iter))
            except (StopIteration, ValueError):
                pass

    cur = conn.cursor()

    # Get version_id
    cur.execute("SELECT id FROM version ORDER BY id DESC LIMIT 1")
    vid = cur.fetchone()[0]

    # Query cards
    if builder_filter is not None:
        cur.execute(
            "SELECT dbf_id, data FROM card_raw WHERE version_id = %s "
            "AND data->>'m_cardTextBuilderType' = %s "
            "ORDER BY dbf_id OFFSET %s LIMIT %s",
            (vid, str(builder_filter), start, count),
        )
    else:
        cur.execute(
            "SELECT dbf_id, data FROM card_raw WHERE version_id = %s "
            "ORDER BY dbf_id OFFSET %s LIMIT %s",
            (vid, start, count),
        )

    cards = {}
    for dbf_id, data in cur.fetchall():
        cards[dbf_id] = {
            "builder_type": data.get("m_cardTextBuilderType", 0),
            "cardID": data.get("m_noteMiniGuid", ""),
            "text": {
                loc: data.get("m_textInHand", {}).get(loc, "")
                for loc in data.get("m_textInHand", {})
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
        "SELECT dbf_id, tag_id, tag_value, is_power_keyword, is_reference "
        "FROM card_tag WHERE version_id = %s AND dbf_id = ANY(%s) "
        "ORDER BY dbf_id, tag_id",
        (vid, dbf_ids),
    )
    for dbf_id, tag_id, tag_value, is_pk, is_ref in cur.fetchall():
        tag_info = tag_value
        if is_pk or is_ref:
            flags = []
            if is_pk:
                flags.append("pk")
            if is_ref:
                flags.append("ref")
            tag_info = f"{tag_value}|{'|'.join(flags)}"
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
