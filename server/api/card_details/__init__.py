"""card_details — 卡牌详情页/抽屉的全部后端逻辑。

子模块:
- record.py:   CardRecord — 单卡快照，自加载 + 全缓存
- identity.py: 身份 chip 组装（消费 CardRecord）
- stats.py:    属性 stat 组装（消费 CardRecord）
- api.py:      FastAPI router (GET /cards/{id}, POST /cards/{id}/queue-regen)
"""

from __future__ import annotations

from .api import router
from .display.identity import build_identity
from .record import CardRecord
from .display.stats import build_stats

__all__ = ["router", "CardRecord", "build_identity", "build_stats"]
