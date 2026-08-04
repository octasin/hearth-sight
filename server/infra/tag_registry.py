"""Tag registry — lazy-loads config/tag_registry.toml, caches for process lifetime.

提供 name → tag_id 反向索引 + 安全的 name/aliases 修改。
"""

from __future__ import annotations

from functools import cached_property

from .toml_store import TomlStore


class TagRegistry(TomlStore):
    def __init__(self) -> None:
        super().__init__("config/tag_registry.toml")

    # ── 反向索引 ──

    @cached_property
    def _index(self) -> dict[str, int]:
        idx: dict[str, int] = {}
        for tid_str, meta in self.data.get("tags", {}).items():
            tid = int(tid_str)
            for alias in meta.get("aliases", []):
                if alias:
                    idx[alias.lower()] = tid
            gtn = meta.get("game_tag_name", "")
            if gtn:
                idx[gtn.lower()] = tid
            name = meta.get("name", "")
            if name:
                idx[name.lower()] = tid
        return idx

    def find_tag(self, key: str) -> int | None:
        """按 name / game_tag_name / alias 查 tag_id，忽略大小写。"""
        return self._index.get(key.lower())

    # ── 名称可用性检查 ──

    def check_name(self, key: str, exclude_tag_id: int = 0) -> int | None:
        """检查名称是否可用。返回占用它的 tag_id，None 表示可用。"""
        existing = self._index.get(key.lower())
        if existing is not None and existing != exclude_tag_id:
            return existing
        return None

    def check_aliases(self, aliases: list[str], exclude_tag_id: int = 0) -> dict[str, int]:
        """检查别名列表。返回冲突项 {alias: occupied_by_tag_id}。"""
        conflicts: dict[str, int] = {}
        for a in aliases:
            c = self.check_name(a, exclude_tag_id)
            if c is not None:
                conflicts[a] = c
        return conflicts

    # ── 安全修改 ──

    def set_name(self, tag_id: int, name: str) -> None:
        """修改 tag 的 display name。调用方应先 check_name。"""
        key = str(tag_id)
        tag = self.data["tags"][key]
        old = tag.get("name", "")
        if old == name:
            return

        if name:
            existing = self._index.get(name.lower())
            if existing is not None and existing != tag_id:
                raise ValueError(f"name '{name}' collides with tag {existing}")
            self._index[name.lower()] = tag_id

        if name:
            tag["name"] = name
        else:
            tag.pop("name", None)

        if old:
            k = old.lower()
            if self._index.get(k) == tag_id:
                del self._index[k]

    def set_aliases(self, tag_id: int, aliases: list[str]) -> None:
        """修改 tag 的别名列表。调用方应先 check_aliases。"""
        key = str(tag_id)
        tag = self.data["tags"][key]
        old_aliases = tag.get("aliases", [])

        # 先全量验证，全部通过后再写 _index，避免部分污染
        for alias in aliases:
            existing = self._index.get(alias.lower())
            if existing is not None and existing != tag_id:
                raise ValueError(f"alias '{alias}' collides with tag {existing}")

        for alias in aliases:
            self._index[alias.lower()] = tag_id

        tag["aliases"] = aliases
        for a in old_aliases:
            if a not in aliases:
                k = a.lower()
                if self._index.get(k) == tag_id:
                    del self._index[k]

    # ── overload ──

    def prefix_search(self, prefix: str, limit: int = 8) -> list[dict]:
        """前缀匹配字段名。返回 [{name, type, detail}]，按 name 排序。"""
        plow = prefix.lower()
        matches: list[dict] = []
        seen: set[str] = set()

        for tid_str, meta in self.data.get("tags", {}).items():
            tid = int(tid_str)
            display = meta.get("name") or meta.get("game_tag_name") or tid_str

            # Collect all names for this tag (original case)
            names: list[str] = []
            if meta.get("name"):
                names.append(meta["name"])
            if meta.get("game_tag_name"):
                names.append(meta["game_tag_name"])
            for alias in meta.get("aliases", []):
                if alias:
                    names.append(alias)

            for n in names:
                if n.lower() not in seen and n.lower().startswith(plow):
                    seen.add(n.lower())
                    tag_type = meta.get("type", "unknown")
                    matches.append({
                        "name": n,
                        "type": "tag",
                        "detail": f"tag · {tag_type}",
                    })

        matches.sort(key=lambda m: m["name"].lower())
        return matches[:limit]

    def reload(self) -> None:
        super().reload()
        try:
            del self._index
        except AttributeError:
            pass


tag_registry = TagRegistry()
