"""bg_darkmoon.py — card_view_bg_darkmoon 的 Python 替代。"""

from . import common
from src.server.infra.game_tag import GameTag

TAG_IDS = [GameTag.BG_DARKMOON_POOL, GameTag.TECH_LEVEL, GameTag.CARD_TYPE, GameTag.ATK, GameTag.HEALTH]   # 宝藏等级, 星级, card_type, 攻击, 生命


def build(cur, dbf_ids: list[int], vid: int) -> list[dict]:
    if not dbf_ids:
        return []

    tags = common.batch_card_tag(cur, vid, dbf_ids, TAG_IDS)
    names = common.batch_asset_data(cur, vid, dbf_ids)
    texts = common.batch_card_text(cur, vid, dbf_ids)

    rows = []
    for dbf in dbf_ids:
        t = tags.get(dbf, {})
        nm = names.get(dbf, ("", ""))

        # 攻击/生命仅在 card_type = 4 (minion) 时显示
        is_minion = t.get(GameTag.CARD_TYPE, 0) == 4

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名称": nm[0] or "",
            "宝藏等级": t.get(GameTag.BG_DARKMOON_POOL, 0) or 0,
            "星级": t.get(GameTag.TECH_LEVEL, 0) or 0,
            "攻击": t.get(47) if is_minion else None,
            "生命": t.get(45) if is_minion else None,
            "卡牌描述": texts.get(dbf) or "",
        })

    return rows
