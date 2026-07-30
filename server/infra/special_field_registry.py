"""Special field registry — lazy-loads config/special_fields.toml, caches for process lifetime."""

from __future__ import annotations

from .toml_store import TomlStore


class SpecialFieldRegistry(TomlStore):
    def __init__(self) -> None:
        super().__init__("config/special_fields.toml")


special_field_registry = SpecialFieldRegistry()
