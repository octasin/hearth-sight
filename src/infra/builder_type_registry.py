"""CardTextBuilderType enum registry — lazy-loads from DLL via enum_extractor, cached for process lifetime."""

from functools import lru_cache

from src.infra.enum_extractor import enum_extractor


@lru_cache
def get_builder_type_names() -> dict[int, str]:
    """Return {type_id: enum_name} for all CardTextBuilderType values.

    Calls enum_extractor on first invocation, @lru_cache for process lifetime.
    Returns the dict on success, or an error tuple on failure.
    """
    return enum_extractor.extract("Assets.Card.CardTextBuilderType")
