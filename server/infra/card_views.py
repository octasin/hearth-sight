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
        self._loaded = True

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
