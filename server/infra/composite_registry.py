"""Composite registry — lazy-loads config/composites.toml, caches for process lifetime."""

from __future__ import annotations

from .toml_store import TomlStore


class CompositeRegistry(TomlStore):
    def __init__(self) -> None:
        super().__init__("config/composites.toml")

    def prefix_search(self, prefix: str, limit: int = 8) -> list[dict]:
        """前缀匹配字段名。返回 [{name, type, detail}]，按 name 排序。"""
        plow = prefix.lower()
        matches: list[dict] = []
        seen: set[str] = set()

        for field in self.data.get("fields", []):
            label = field.get("label", "")
            if label and label.lower() not in seen and label.lower().startswith(plow):
                seen.add(label.lower())
                matches.append({
                    "name": label,
                    "type": "composite",
                    "detail": f"复合字段 · {field.get('type', '')}",
                })

        matches.sort(key=lambda m: m["name"].lower())
        return matches[:limit]


composite_registry = CompositeRegistry()
