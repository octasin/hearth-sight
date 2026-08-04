"""card_views.toml 内存缓存 — 服务启动时加载，提供按 id 查找。"""

from __future__ import annotations

import tomllib

from src.infra.paths import paths


class CardViews:
    """card_views.toml 单例。id → view 快速查找。"""

    def __init__(self) -> None:
        self._loaded = False
        self.categories: list[dict] = []
        self._by_id: dict[str, dict] = {}

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        self._load()

    def _load(self) -> None:
        path = paths.root() / "config" / "card_views.toml"
        with open(path, "rb") as f:
            data = tomllib.load(f)

        self.categories = data.get("categories", [])
        self._by_id.clear()
        for cat in self.categories:
            for view in cat.get("views", []):
                vid = view.get("id")
                if vid:
                    self._by_id[vid] = view
                # order_by stable field → 注入 text 供前端展示
                self._inject_order_text(view)
        self._loaded = True

    @staticmethod
    def _inject_order_text(view: dict) -> None:
        order_by = view.get("order_by")
        if not order_by:
            return
        from src.server.search.field_resolver import resolve_from_stable, field_to_display_name
        for entry in order_by:
            field_spec = entry.get("field")
            if field_spec and "text" not in entry:
                resolved = resolve_from_stable(field_spec)
                if resolved is not None:
                    entry["text"] = field_to_display_name(resolved)

    def load(self) -> None:
        self._ensure_loaded()

    def reload(self) -> None:
        self._loaded = False
        self._by_id.clear()
        self._load()

    def get(self, view_id: str) -> dict | None:
        self._ensure_loaded()
        return self._by_id.get(view_id)

    def __contains__(self, view_id: str) -> bool:
        self._ensure_loaded()
        return view_id in self._by_id


card_views = CardViews()
