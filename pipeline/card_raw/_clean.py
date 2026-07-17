"""CARD asset record cleaning — locale expansion, event ID conversion."""

from src.infra.locale_text import LOCALES  # noqa: F401 — re-export for external consumers


# ── CARD record cleaning ────────────────────────────────────────────────────────

def clean_card(rec, event_map, tracker):
    """Clean a single CARD record: expand locale dicts, convert event IDs."""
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
