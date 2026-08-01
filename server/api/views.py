"""card_views API — 返回侧栏导航树。"""

from fastapi import APIRouter

from src.server.infra.card_views import card_views as _cv

router = APIRouter(prefix="/api")


@router.get("/views")
async def get_views():
    """返回 card_views.toml 的 categories 数据，供前端渲染侧栏。"""
    _cv.load()
    return {"categories": _cv.categories}
