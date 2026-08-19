"""hero_skin.py — card_view_hero_skin 的 Python 替代。"""

from . import common
from src.server.infra.game_tag import GameTag


TAG_IDS = [GameTag.HERO_SKIN_ID, GameTag.RARITY, GameTag.CLASS]  # mythic, rarity, class


def build(cur, dbf_ids: list[int], vid: int) -> list[dict]:
    if not dbf_ids:
        return []

    tags = common.batch_card_tag(cur, vid, dbf_ids, TAG_IDS)
    names = common.batch_asset_data(cur, vid, dbf_ids)

    rows = []
    for dbf in dbf_ids:
        t = tags.get(dbf, {})
        nm = names.get(dbf, ("", ""))

        mythic = t.get(GameTag.HERO_SKIN_ID, 0) or 0
        rv = t.get(203)
        cv = t.get(199)

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名称": nm[0] or "",
            "神话": '<span class="mythic-chip">神话</span>' if mythic > 0 else "",
            "稀有度": common.chip_rarity(common.enum_label("s_rarityNames", rv)),
            "职业": common.chip_class(common.enum_label("s_classNames", cv)),
        })

    return rows
