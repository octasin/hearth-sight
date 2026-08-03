"""
FastAPI server — tag editor + card browser.

启动方式：
  - 正常模式：  uv run uvicorn src.server.main:app --port 8000
  - 调试模式：  DEBUG=1 uv run uvicorn src.server.main:app --port 8000
    调试模式激活 /api/card-text-debug 路由（暴露服务端+反编译源码）。
"""

import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from src.infra.paths import paths

from .api.card_details import router as cards_router
from .api.tags import router as tags_router
from .api.sets import router as sets_router
from .api.card_asset_registry import router as card_asset_registry_router
from .api.search import router as search_router
from .api.views import router as views_router


app = FastAPI(title="炉石卡查")

app.include_router(tags_router)
app.include_router(cards_router)
app.include_router(sets_router)
app.include_router(card_asset_registry_router)
app.include_router(search_router)
app.include_router(views_router)

# card-text-debug 仅在 DEBUG=1 时注册——暴露服务端+反编译源码
if os.environ.get("DEBUG") == "1":
    from .api.card_text_debug import router as card_text_debug_router
    app.include_router(card_text_debug_router)


@app.on_event("startup")
def _startup() -> None:
    from src.infra.pg import connect, register_types, init_pool
    init_pool()
    conn = connect()
    try:
        register_types(conn)
        # Python table view builders 缓存（替代 PG card_view_* 函数）
        from src.server.table_views import load_caches as load_tv_caches
        load_tv_caches(conn.cursor())
    finally:
        conn.close()

    # ── 预热懒加载缓存 ──
    from src.server.infra.tag_enum import tag_enum
    from src.server.infra.set_registry import set_registry
    from src.server.infra.card_race import card_race
    from src.server.infra.keyword_text import keyword_text
    from src.server.infra.tag_registry import tag_registry
    from src.server.infra.card_asset_registry import card_asset_registry
    from src.server.infra.card_views import card_views
    from src.server.infra.composite_registry import composite_registry
    from src.server.infra.special_field_registry import special_field_registry

    tag_enum.load()
    set_registry.load()
    card_race.load()
    keyword_text.load()
    tag_registry.load()
    card_asset_registry.load()
    composite_registry.load()
    special_field_registry.load()
    card_views.load()


# Static files
_web_dir = paths.root() / "src" / "web"
if _web_dir.exists():
    app.mount("/web", StaticFiles(directory=str(_web_dir)), name="web")

_image_dir = paths.root() / "artifacts" / "card_images"
if _image_dir.exists():
    app.mount("/images", StaticFiles(directory=str(_image_dir)), name="images")
