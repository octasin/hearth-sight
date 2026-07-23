"""CardTextBuilderType enum registry — lazy-loads from DLL via enum_extractor, cached for process lifetime."""

from src.infra.enum_extractor import enum_extractor

_cache: dict[int, str] | None = None


def get_builder_type_names():
    """Return {type_id: enum_name} for all CardTextBuilderType values.

    Calls enum_extractor on first invocation, caches result for process lifetime.
    Returns the dict on success, or an error tuple on failure.
    """
    global _cache
    if _cache is not None:
        return _cache

    result = enum_extractor.extract("Assets.Card.CardTextBuilderType")
    _cache = result
    return _cache
