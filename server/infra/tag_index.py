"""Tag index — name → tag_id 反向映射。

从 tag_registry 构建，支持 name / game_tag_name / aliases 三种来源。
加载后缓存，首次访问时构建。
"""

from __future__ import annotations

from functools import cached_property

from .tag_registry import tag_registry


class TagIndex:
    """tag_registry 的反向索引：任意名称 → tag_id。

    构建规则：
    - 全小写 name → tag_id
    - 全小写 game_tag_name → tag_id
    - 全小写 aliases → tag_id
    多个 tag 共用一个名称时，后出现的覆盖（name > game_tag_name > alias）。
    """

    def __init__(self) -> None:
        self._tags = tag_registry
        self._index: dict[str, int] | None = None

    def _build(self) -> dict[str, int]:
        idx: dict[str, int] = {}
        for tid_str, meta in self._tags.data.get("tags", {}).items():
            tid = int(tid_str)

            # aliases — 最低优先级
            for alias in meta.get("aliases", []):
                if alias:
                    idx[alias.lower()] = tid

            # game_tag_name — 中优先级
            gtn = meta.get("game_tag_name", "")
            if gtn:
                idx[gtn.lower()] = tid

            # name — 最高优先级
            name = meta.get("name", "")
            if name:
                idx[name.lower()] = tid

        return idx

    @property
    def _idx(self) -> dict[str, int]:
        if self._index is None:
            self._index = self._build()
        return self._index

    def reload(self) -> None:
        """强制重建索引（tag_registry 修改后调用）。"""
        self._tags.reload()
        self._index = None

    def get(self, key: str) -> int | None:
        """按名称查 tag_id，不区分大小写。"""
        return self._idx.get(key.lower())

    def __contains__(self, key: str) -> bool:
        return key.lower() in self._idx


tag_index = TagIndex()
