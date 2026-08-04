"""Special field registry — lazy-loads config/special_fields.toml, caches for process lifetime."""

from __future__ import annotations

from .toml_store import TomlStore


class SpecialFieldRegistry(TomlStore):
    def __init__(self) -> None:
        super().__init__("config/special_fields.toml")

    def prefix_search(self, prefix: str, limit: int = 8) -> list[dict]:
        """前缀匹配字段名。返回 [{name, type, detail}]，按 name 排序。"""
        plow = prefix.lower()
        matches: list[dict] = []
        seen: set[str] = set()

        for key, meta in self.data.get("fields", {}).items():
            names: list[str] = []
            if meta.get("label"):
                names.append(meta["label"])
            for alias in meta.get("aliases", []):
                if alias:
                    names.append(alias)

            for n in names:
                if n.lower() not in seen and n.lower().startswith(plow):
                    seen.add(n.lower())
                    st = meta.get("type", "")
                    matches.append({
                        "name": n,
                        "type": "special",
                        "detail": f"special · {st}",
                    })

        matches.sort(key=lambda m: m["name"].lower())
        return matches[:limit]


special_field_registry = SpecialFieldRegistry()
