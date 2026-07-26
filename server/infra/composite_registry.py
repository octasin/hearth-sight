"""Composite registry — lazy-loads config/composites.toml, caches for process lifetime."""

from __future__ import annotations

from .toml_store import TomlStore


class CompositeRegistry(TomlStore):
    def __init__(self) -> None:
        super().__init__("config/composites.toml")


composite_registry = CompositeRegistry()
