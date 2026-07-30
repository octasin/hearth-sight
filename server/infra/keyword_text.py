"""keyword_text — PG keyword_text 表的内存缓存。

服务启动时从 PG 全量加载，构建 tag_id ↔ name 双向索引。
加载后零 DB 查询。
"""

from __future__ import annotations

from typing import Any, cast

from src.infra.locale_text import locale_to_dict
from src.infra.pg import connect


class KeywordText:
    """keyword_text 双向索引。

      - _forward:  tag_id → {"name": {locale: str}, "sort_order": int}
      - _reverse:  name_zhCN → tuple[tag_id, ...]

    首次访问时自动从 PG 加载。多 tag_id 共享同一 name 时反向 tuple 包含所有。
    """

    def __init__(self) -> None:
        self._forward: dict[int, dict[str, Any]] = {}
        self._reverse: dict[str, tuple[int, ...]] = {}
        self._sorted_ids: list[int] = []
        self._loaded = False

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute("SELECT tag_id, name, sort_order FROM keyword_text ORDER BY sort_order")
            rows = cur.fetchall()
        finally:
            conn.close()

        raw_rev: dict[str, list[int]] = {}
        for tag_id, name_val, sort_order in rows:
            name_dict = locale_to_dict(name_val)
            self._forward[tag_id] = {"name": name_dict, "sort_order": sort_order}
            self._sorted_ids.append(tag_id)
            label_zh = name_dict.get("zhCN", "")
            if label_zh:
                raw_rev.setdefault(label_zh, []).append(tag_id)

        self._reverse = {lbl: tuple(sorted(vals)) for lbl, vals in raw_rev.items()}
        self._loaded = True

    def load(self) -> None:
        """公开入口：确保已加载（幂等，可调用多次）。"""
        self._ensure_loaded()

    # ── 查询 ──

    def get_name(self, tag_id: int, locale: str = "zhCN") -> str | None:
        """tag_id → name。不存在返回 None。"""
        self._ensure_loaded()
        entry = self._forward.get(tag_id)
        if entry is None:
            return None
        return cast(dict[str, str], entry["name"]).get(locale)

    def get_names(self, tag_id: int) -> dict[str, str] | None:
        """tag_id → {locale: text} 全量。不存在返回 None。"""
        self._ensure_loaded()
        entry = self._forward.get(tag_id)
        if entry is None:
            return None
        return dict(cast(dict[str, str], entry["name"]))

    def get_id(self, name: str) -> tuple[int, ...]:
        """name_zhCN → tag_id。不存在时返回空 tuple ()。"""
        self._ensure_loaded()
        return self._reverse.get(name, ())

    def ids(self) -> list[int]:
        """全部 tag_id，按 sort_order 排序。"""
        self._ensure_loaded()
        return list(self._sorted_ids)

    @property
    def count(self) -> int:
        self._ensure_loaded()
        return len(self._forward)


keyword_text = KeywordText()
