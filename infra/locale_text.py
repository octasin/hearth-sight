"""Shared utilities for constructing locale_text SQL expressions."""

LOCALES = [
    "enUS", "deDE", "esES", "esMX", "frFR", "itIT",
    "jaJP", "koKR", "plPL", "ptBR", "ruRU", "thTH", "zhCN", "zhTW",
]


def _pg_escape(s):
    """Escape a string for use as a PostgreSQL string literal."""
    if s is None:
        return "NULL"
    return "'" + str(s).replace("'", "''") + "'"


def build_locale_text(getter):
    """Build a ROW(...)::locale_text SQL expression.

    getter(locale) → str or None.  Builds a 14-element ROW constructor cast
    to locale_text.  Returns the SQL text (not a parameter).
    """
    parts = [_pg_escape(getter(loc) or "") for loc in LOCALES]
    return "ROW(" + ",".join(parts) + ")::locale_text"
