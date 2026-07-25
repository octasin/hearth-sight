"""FastAPI server — tag editor + card browser."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from .api.cards import router as cards_router
from .api.tags import router as tags_router
from .api.sets import router as sets_router
from .api.card_text_debug import router as card_text_debug_router

app = FastAPI(title="炉石卡查")

app.include_router(tags_router)
app.include_router(cards_router)
app.include_router(sets_router)
app.include_router(card_text_debug_router)

# Static files
_web_dir = Path(__file__).resolve().parent.parent / "web"
if _web_dir.exists():
    app.mount("/web", StaticFiles(directory=str(_web_dir)), name="web")

_image_dir = Path(__file__).resolve().parent.parent.parent / "artifacts" / "card_images"
if _image_dir.exists():
    app.mount("/images", StaticFiles(directory=str(_image_dir)), name="images")
