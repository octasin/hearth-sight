"""Tag enum — tag_enum PG 表的内存缓存。

服务启动时从 PG 全量加载（466 行 / 15 variant），构建 variant → {value↔label} 双向字典。
加载后零 DB 查询，只在显式 reload() 时刷新。

用法:
    from src.server.infra.tag_enum import tag_enum

    tag_enum.get_label("s_classNames", 4)              # → "法师"
    tag_enum.get_label("s_classNames", 4, "enUS")      # → "Mage"
    tag_enum.get_labels("s_classNames", 4)              # → {"zhCN": "法师", "enUS": "Mage", ...}
    tag_enum.get_value("s_classNames", "法师")           # → (4,)
    tag_enum.labels("s_classNames")                     # → {0: {"zhCN": "INVALID", ...}, 1: {...}, ...}
"""

from __future__ import annotations

from src.infra.locale_text import LOCALES
from src.infra.pg import connect


class TagEnum:
    """tag_enum 双向字典缓存。

    以 variant 为 key：
      - _forward:  variant → {value: {locale: text}}
      - _reverse:  variant → {label_zhCN: tuple[value, ...]}

    首次访问时自动从 PG 加载。多 value 映射到同一 label 时
    （如"经典"→[3, 1646]），反向 tuple 包含所有 value 并升序排列。
    """

    def __init__(self) -> None:
        self._forward: dict[str, dict[int, dict[str, str]]] = {}
        self._reverse: dict[str, dict[str, tuple[int, ...]]] = {}
        self._loaded = False

    # ── 加载 ──

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        self._load()

    def _load(self) -> None:
        """从 PG 全量加载 tag_enum，构建双向索引。"""
        locale_cols = ", ".join(f"(label ->> '{loc}')" for loc in LOCALES)
        conn = connect()
        try:
            cur = conn.cursor()
            cur.execute(
                f"SELECT variant, value, {locale_cols} FROM tag_enum ORDER BY variant, value"
            )
            raw_rev: dict[str, dict[str, list[int]]] = {}
            for row in cur.fetchall():
                variant = row[0]
                value = row[1]
                locale_dict = {loc: (row[i + 2] or "") for i, loc in enumerate(LOCALES)}
                fwd = self._forward.setdefault(variant, {})
                fwd[value] = locale_dict

                rev = raw_rev.setdefault(variant, {})
                label_zh = locale_dict.get("zhCN", "")
                if label_zh:
                    rev.setdefault(label_zh, []).append(value)

            self._reverse = {
                v: {lbl: tuple(sorted(vals)) for lbl, vals in d.items()}
                for v, d in raw_rev.items()
            }
        finally:
            conn.close()
        self._loaded = True

    def load(self) -> None:
        """公开入口：确保已加载（幂等，可调用多次）。"""
        self._ensure_loaded()

    def reload(self) -> None:
        """强制从 PG 重新加载（管线更新 tag_enum 后调用）。"""
        self._forward.clear()
        self._reverse.clear()
        self._loaded = False
        self._load()

    # ── 查询 ──

    def get_label(self, variant: str, value: int, locale: str = "zhCN") -> str | None:
        """value → label，默认 zhCN。不存在返回 None。"""
        self._ensure_loaded()
        entry = self._forward.get(variant, {}).get(value)
        return entry.get(locale) if entry else None

    def get_labels(self, variant: str, value: int) -> dict[str, str] | None:
        """value → {locale: text} 全量。不存在返回 None。"""
        self._ensure_loaded()
        entry = self._forward.get(variant, {}).get(value)
        return dict(entry) if entry else None

    def get_value(self, variant: str, label: str) -> tuple[int, ...]:
        """label_zhCN → value。不存在时返回空 tuple ()。"""
        self._ensure_loaded()
        return self._reverse.get(variant, {}).get(label, ())

    def labels(self, variant: str) -> dict[int, dict[str, str]]:
        """variant 的 {value: {locale: text}} 字典。variant 不存在时返回空 dict。"""
        self._ensure_loaded()
        return {v: dict(d) for v, d in self._forward.get(variant, {}).items()}

    def values(self, variant: str) -> dict[str, tuple[int, ...]]:
        """variant 的 {label_zhCN: tuple[value, ...]} 字典。variant 不存在时返回空 dict。"""
        self._ensure_loaded()
        return dict(self._reverse.get(variant, {}))

    def parse_bitfield(self, variant: str, value: int) -> list[dict] | None:
        """bitfield 值 → [{label, bit}, ...]。variant 不存在时返回 None。"""
        self._ensure_loaded()
        fwd = self._forward.get(variant, {})
        if not fwd:
            return None

        bits: list[dict] = []
        v = value
        for enum_val, locale_dict in sorted(fwd.items()):
            if enum_val <= 0:
                continue
            bit_val = 1 << (enum_val - 1)
            if (v & bit_val) == bit_val:
                bits.append({"label": locale_dict.get("zhCN", ""), "bit": bit_val})
                v &= ~bit_val
        if v:
            bits.append({"label": None, "bit": v})
        return bits if bits else None

    # ── 元信息 ──

    @property
    def variants(self) -> list[str]:
        """所有已知 variant 名。"""
        self._ensure_loaded()
        return sorted(self._forward.keys())

    def __contains__(self, variant: str) -> bool:
        self._ensure_loaded()
        return variant in self._forward

    def __len__(self) -> int:
        self._ensure_loaded()
        return sum(len(f) for f in self._forward.values())


tag_enum = TagEnum()
