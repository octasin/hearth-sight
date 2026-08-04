"""Card asset registry — lazy-loads config/card_asset_registry.toml, caches for process lifetime.

提供 name → field_name 反向索引 + 安全的 name/aliases 修改。
"""

from __future__ import annotations

from functools import cached_property

from .toml_store import TomlStore


class CardAssetRegistry(TomlStore):
    def __init__(self) -> None:
        super().__init__("config/card_asset_registry.toml")

    # ── 反向索引 ──

    @cached_property
    def _index(self) -> dict[str, str]:
        idx: dict[str, str] = {}
        for field_name, meta in self.data.get("fields", {}).items():
            for alias in meta.get("aliases", []):
                if alias:
                    idx[alias.lower()] = field_name
            name = meta.get("name", "")
            if name:
                idx[name.lower()] = field_name
        return idx

    def find_field(self, key: str) -> str | None:
        """按 name / alias 查 field_name，忽略大小写。"""
        return self._index.get(key.lower())

    # ── 名称可用性检查 ──

    def check_name(self, key: str, exclude_field: str = "") -> str | None:
        """检查名称是否可用。返回占用它的 field_name，None 表示可用。"""
        existing = self._index.get(key.lower())
        if existing is not None and existing != exclude_field:
            return existing
        return None

    def check_aliases(self, aliases: list[str], exclude_field: str = "") -> dict[str, str]:
        """检查别名列表。返回冲突项 {alias: occupied_by_field}。"""
        conflicts: dict[str, str] = {}
        for a in aliases:
            c = self.check_name(a, exclude_field)
            if c is not None:
                conflicts[a] = c
        return conflicts

    # ── 安全修改 ──

    def set_name(self, field_name: str, name: str) -> None:
        """修改 field 的 display name。调用方应先 check_name。"""
        field = self.data["fields"][field_name]
        old = field.get("name", "")
        if old == name:
            return

        if name:
            existing = self._index.get(name.lower())
            if existing is not None and existing != field_name:
                raise ValueError(f"name '{name}' collides with field '{existing}'")
            self._index[name.lower()] = field_name

        if name:
            field["name"] = name
        else:
            field.pop("name", None)

        if old:
            k = old.lower()
            if self._index.get(k) == field_name:
                del self._index[k]

    def set_aliases(self, field_name: str, aliases: list[str]) -> None:
        """修改 field 的别名列表。调用方应先 check_aliases。"""
        field = self.data["fields"][field_name]
        old_aliases = field.get("aliases", [])

        # 先全量验证，全部通过后再写 _index，避免部分污染
        for alias in aliases:
            existing = self._index.get(alias.lower())
            if existing is not None and existing != field_name:
                raise ValueError(f"alias '{alias}' collides with field '{existing}'")

        for alias in aliases:
            self._index[alias.lower()] = field_name

        field["aliases"] = aliases
        for a in old_aliases:
            if a not in aliases:
                k = a.lower()
                if self._index.get(k) == field_name:
                    del self._index[k]

    # ── overload ──

    def prefix_search(self, prefix: str, limit: int = 8) -> list[dict]:
        """前缀匹配字段名。返回 [{name, type, detail}]，按 name 排序。"""
        plow = prefix.lower()
        matches: list[dict] = []
        seen: set[str] = set()

        for field_name, meta in self.data.get("fields", {}).items():
            names: list[str] = []
            if meta.get("name"):
                names.append(meta["name"])
            for alias in meta.get("aliases", []):
                if alias:
                    names.append(alias)

            for n in names:
                if n.lower() not in seen and n.lower().startswith(plow):
                    seen.add(n.lower())
                    asset_type = meta.get("type", "string")
                    matches.append({
                        "name": n,
                        "type": "card_asset",
                        "detail": f"card_asset · {asset_type}",
                    })

        matches.sort(key=lambda m: m["name"].lower())
        return matches[:limit]

    def reload(self) -> None:
        super().reload()
        try:
            del self._index
        except AttributeError:
            pass


card_asset_registry = CardAssetRegistry()
