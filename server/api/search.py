"""搜索 API — 查询解析 + 卡牌搜索。"""

from fastapi import APIRouter, Query, Request

from src.server.search.parser import parse_query

router = APIRouter(prefix="/api")


@router.get("/search/parse")
def search_parse(q: str = Query(default="", description="查询表达式")):
    """解析查询字符串，返回结构化 AST。

    逐单元独立解析，坏单元标记 error 而非整体失败。
    """
    if not q.strip():
        return {"or_groups": [], "warnings": []}
    return parse_query(q)


@router.post("/cards/search")
async def cards_search(request: Request):
    """接收前端解析好的 AST，返回卡牌列表。

    当前为骨架阶段，返回 mock 数据。
    后续接入第二遍值解析 + SQL builder。
    """
    body = await request.json()
    or_groups = body.get("or_groups", [])

    # 统计条件（仅用于 mock 响应）
    total_units = sum(len(g) for g in or_groups)
    enabled_units = sum(
        1 for g in or_groups for u in g
        if u.get("kind") != "error"
    )

    # Mock 卡牌数据
    if enabled_units == 0:
        return {"cards": [], "total": 0}

    mock_cards = [
        {"dbf_id": 1084,  "name": "炎爆术",    "cost": 10, "card_type": "法术"},
        {"dbf_id": 521,   "name": "火球术",    "cost": 4,  "card_type": "法术"},
        {"dbf_id": 40496, "name": "寒冰箭",    "cost": 2,  "card_type": "法术"},
        {"dbf_id": 559,   "name": "吉安娜",    "cost": 0,  "card_type": "英雄"},
        {"dbf_id": 1066,  "name": "奥术智慧",  "cost": 3,  "card_type": "法术"},
        {"dbf_id": 39117, "name": "幸运币",    "cost": 0,  "card_type": "法术"},
        {"dbf_id": 526,   "name": "暴风雪",    "cost": 6,  "card_type": "法术"},
        {"dbf_id": 315,   "name": "变形术",    "cost": 4,  "card_type": "法术"},
    ]

    return {
        "cards": mock_cards,
        "total": len(mock_cards),
        "units": total_units,
        "enabled": enabled_units,
    }
