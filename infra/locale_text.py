"""Locale list and locale_text conversion utilities."""

from typing import Any

LOCALES = [
    "enUS", "deDE", "esES", "esMX", "frFR", "itIT",
    "jaJP", "koKR", "plPL", "ptBR", "ruRU", "thTH", "zhCN", "zhTW",
]


def locale_to_dict(val: Any) -> dict[str, str]:
    """Convert a locale_text value to {locale: text} dict.

    Handles both namedtuple (when psycopg2 composite is registered) and
    raw string tuple format (when composite is not registered).
    """
    if val is None:
        return {loc: "" for loc in LOCALES}

    # namedtuple format (composite registered)
    if not isinstance(val, str):
        return {loc: getattr(val, loc, "") for loc in LOCALES}

    # raw string tuple format: ("val1","val2",,,...,)
    # strip outer parens, split by comma outside quotes
    inner = val.strip()
    if inner.startswith("(") and inner.endswith(")"):
        inner = inner[1:-1]

    parts = _split_pg_tuple(inner)
    result = {}
    for i, loc in enumerate(LOCALES):
        v = parts[i].strip() if i < len(parts) else ""
        if v.startswith('"') and v.endswith('"'):
            v = v[1:-1]
        result[loc] = v
    return result


def _split_pg_tuple(s: str) -> list[str]:
    """Split a PG tuple string by top-level commas (respecting quoted strings)."""
    parts: list[str] = []
    current: list[str] = []
    in_quotes = False
    for ch in s:
        if ch == '"':
            in_quotes = not in_quotes
            current.append(ch)
        elif ch == ',' and not in_quotes:
            parts.append(''.join(current))
            current = []
        else:
            current.append(ch)
    parts.append(''.join(current))
    return parts
