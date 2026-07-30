"""Set registry — set_registry PG 表的内存缓存。

服务启动时从 PG 全量加载（59 行），提供 set_id ↔ enum_name 双向查找、
全 locale 显示名、全集排序列表、以及 is_wild / is_standard 的读写。

用法:
    from src.server.infra.set_registry import set_registry

    sr = set_registry
    sr.get(3)                  # → {"set_id": 3, "enum_name": "EXPERT1", ...}
    sr.find_by_enum("EXPERT1") # → 3
    sr.find_by_name("经典")              # → 3（zhCN / enUS）
    sr.find_by_name("クラシック", "jaJP")  # → 3（指定 locale）
    sr.name(3)                 # → {"enUS": "Classic", "zhCN": "经典", ...}
    sr.name(3, "jaJP")         # → "クラシック"
    sr.name(999)               # → {}
    sr.all()                   # → [dict, ...] 按 release_order 排序

    sr.set_wild(3, True)       # → 写 PG + 更新缓存
    sr.set_standard(3, False)
"""

from __future__ import annotations

from typing import Any

from src.infra.pg import connect
from src.server.infra.tag_enum import tag_enum


class SetRegistry:
    """set_registry 缓存。

    _by_id:    set_id → {列名: 值}
    _by_enum:  enum_name → set_id
    _by_name:  locale → {label_lower: set_id}，重名保留最小 set_id
    _order:    set_id 列表，按 release_order 升序
    _names:    set_id → {locale: text}，从 tag_enum s_cardSetNames 加载
    """

    def __init__(self) -> None:
        self._by_id: dict[int, dict[str, Any]] = {}
        self._by_enum: dict[str, int] = {}
        self._by_name: dict[str, dict[str, int]] = {}
        self._order: list[int] = []
        self._names: dict[int, dict[str, str]] = {}
        self._loaded = False

    # ── 加载 ──

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        self._load()

    def _load(self) -> None:
        """从 PG 全量加载 set_registry；显示名从 tag_enum 获取。"""
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute(
                """SELECT set_id, is_wild, is_standard, enum_name,
                          release_order, is_collectible, is_expansion,
                          craftable_when_wild, set_filter_event, standard_event
                   FROM set_registry
                   ORDER BY release_order, set_id"""
            )
            rows = cur.fetchall()
            cols = [d[0] for d in cur.description]
        finally:
            conn.close()

        by_id: dict[int, dict[str, Any]] = {}
        by_enum: dict[str, int] = {}
        order: list[int] = []

        for row in rows:
            d = dict(zip(cols, row))
            sid = d["set_id"]
            by_id[sid] = d
            order.append(sid)
            enum = d.get("enum_name")
            if isinstance(enum, str) and enum:
                by_enum[enum] = sid

        names = tag_enum.labels("s_cardSetNames")

        by_name: dict[str, dict[str, int]] = {}
        for sid, locale_dict in names.items():
            for loc, text in locale_dict.items():
                if not text:
                    continue
                key = text.lower()
                idx = by_name.setdefault(loc, {})
                if key not in idx:
                    idx[key] = sid

        self._by_id = by_id
        self._by_enum = by_enum
        self._by_name = by_name
        self._order = order
        self._names = names
        self._loaded = True

    def load(self) -> None:
        """公开入口：确保已加载（幂等，可调用多次）。"""
        self._ensure_loaded()

    def reload(self) -> None:
        """强制从 PG 重新加载（管线更新后调用）。先刷新 tag_enum。"""
        tag_enum.reload()
        self._loaded = False
        self._load()

    # ── 读 ──

    def get(self, set_id: int) -> dict[str, Any] | None:
        """set_id → 行 dict。不存在返回 None。"""
        self._ensure_loaded()
        return self._by_id.get(set_id)

    def find_by_enum(self, enum_name: str) -> int | None:
        """enum_name → set_id。不存在返回 None。"""
        self._ensure_loaded()
        return self._by_enum.get(enum_name)

    def find_by_name(self, name: str, locale: str | None = None) -> int | None:
        """按显示名查 set_id，大小写不敏感。

        locale=None（默认）：搜 zhCN + enUS。
        locale 指定时只搜该 locale。
        """
        self._ensure_loaded()
        key = name.lower()
        if locale:
            return self._by_name.get(locale, {}).get(key)
        for loc in ("zhCN", "enUS"):
            sid = self._by_name.get(loc, {}).get(key)
            if sid is not None:
                return sid
        return None

    def name(self, set_id: int, locale: str | None = None) -> dict[str, str] | str:
        """set 的显示名。locale=None 返回全量 {locale: text}，指定 locale 返回 str。"""
        self._ensure_loaded()
        names = self._names.get(set_id, {})
        if locale is None:
            return dict(names)
        return names.get(locale, "")

    def all(self) -> list[dict[str, Any]]:
        """全集列表，按 release_order 升序。"""
        self._ensure_loaded()
        return [dict(self._by_id[sid]) for sid in self._order]

    # ── 写 ──

    def _update_bool(self, set_id: int, column: str, value: bool) -> None:
        """写 PG 并更新缓存。PG 失败时不污染缓存。"""
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"UPDATE set_registry SET {column} = %s WHERE set_id = %s",
                (value, set_id),
            )
            if cur.rowcount == 0:
                raise KeyError(f"set_id {set_id} not found")
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._by_id[set_id][column] = value

    def set_wild(self, set_id: int, value: bool) -> None:
        """设置 is_wild。"""
        self._ensure_loaded()
        self._update_bool(set_id, "is_wild", value)

    def set_standard(self, set_id: int, value: bool) -> None:
        """设置 is_standard。"""
        self._ensure_loaded()
        self._update_bool(set_id, "is_standard", value)

    # ── 元信息 ──

    def __len__(self) -> int:
        self._ensure_loaded()
        return len(self._by_id)

    def __contains__(self, set_id: int) -> bool:
        self._ensure_loaded()
        return set_id in self._by_id


set_registry = SetRegistry()
