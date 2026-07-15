from src.infra.locale_text import LOCALES, _pg_escape, build_locale_text  # noqa: F401 — re-export

LOCALE_CARD_FIELDS = ["m_name", "m_shortName", "m_flavorText", "m_howToGetCard"]

# Composite type field names match LOCALES — use lowercase for PG field access.
# When building ROW expressions, PG field names are case-folded to lowercase
# unless quoted.  We use the lowercase form so that (col)."zhCN" access works
# via double-quoted mixed-case, but the ROW constructor uses positional matching.
LOCALE_FIELD_NAMES = [f'"{loc}"' for loc in LOCALES]

def clean_card(rec, event_map, tracker):
    cleaned = {}
    for key, val in rec.items():
        if _is_locale_field(val):
            cleaned[key] = expand_locale(val, tracker)
        elif key.endswith("Event") and isinstance(val, int):
            cleaned[key] = convert_event(val, event_map, tracker)
        else:
            cleaned[key] = val
    return cleaned


def _is_locale_field(val):
    return isinstance(val, dict) and "m_locValues" in val and "m_locId" in val


def expand_locale(field, tracker):
    values = field["m_locValues"]
    if len(values) != len(LOCALES):
        tracker.fatal(
            f"Locale array length is {len(values)}, expected {len(LOCALES)} — format change",
            "card_raw 失败",
            f"多语言数组长度异常: {len(values)}，预期 {len(LOCALES)}",
        )
    return dict(zip(LOCALES, values))


def convert_event(val, event_map, tracker):
    if val in event_map:
        return event_map[val]
    tracker.error(f"Event ID {val} not found in EventMap")
    return f"!UNKNOWN:{val}"


# ── CARD_SET_TIMING parsing ────────────────────────────────────────────────────

def step_parse_set_timing(card_ids, event_map, tracker):
    from src.infra.dbf import dbf

    tracker.info("Reading CARD_SET_TIMING...")
    records = dbf.read_records("CARD_SET_TIMING")
    if dbf.is_error(records):
        tracker.error(f"CARD_SET_TIMING: {dbf.error_message(records)} — all cards get set_id=NULL")
        return {}

    set_map = {}
    # Group by m_cardId
    by_card = {}
    for rec in records:
        cid = rec["m_cardId"]
        eid = rec["m_eventTimingEvent"]
        sid = rec["m_cardSetId"]
        by_card.setdefault(cid, []).append((eid, sid))

    for cid, entries in by_card.items():
        set_map[cid] = resolve_set_id(cid, entries, event_map, card_ids, tracker)

    # Cards without any CARD_SET_TIMING entries: set_id = NULL (no log)
    tracker.info(f"CARD_SET_TIMING resolved — {len(set_map)} cards have set_id")
    return set_map


def resolve_set_id(card_id, entries, event_map, card_ids, tracker):
    if card_id not in card_ids:
        tracker.error(f"CARD_SET_TIMING orphan: card_id={card_id} not in CARD")
        return None

    resolved = []
    for eid, sid in entries:
        name = event_map.get(eid)
        if name is None:
            tracker.error(f"CARD_SET_TIMING event ID {eid} not in EventMap (card_id={card_id})")
            continue
        resolved.append((name, sid))

    # Filter: always + post_* kept; pre_* discarded silently; other discarded with error
    kept = []
    for name, sid in resolved:
        if name == "always":
            kept.append((name, sid))
        elif name.startswith("post_"):
            kept.append((name, sid))
        elif name.startswith("pre_"):
            continue  # discard silently
        else:
            tracker.error(f"CARD_SET_TIMING unknown event '{name}' (card_id={card_id}) — discarded")

    if not kept:
        if resolved:
            tracker.error(f"All CARD_SET_TIMING records discarded for card_id={card_id}")
        return None

    # always takes priority
    always_entries = [(n, s) for n, s in kept if n == "always"]
    if always_entries:
        return always_entries[0][1]

    # First post_*
    first = kept[0]
    # Warn if multiple post_* with different set_ids
    post_sids = {s for n, s in kept if n.startswith("post_")}
    if len(post_sids) > 1:
        tracker.warn(
            f"CARD_SET_TIMING multiple post_* with different set_ids for card_id={card_id}: "
            f"using set_id={first[1]}"
        )
    return first[1]
