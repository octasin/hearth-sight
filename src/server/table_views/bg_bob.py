"""bg_bob.py — card_view_bg_bob 的 Python 替代。"""

from . import common
from src.server.infra.game_tag import GameTag

TAG_IDS = [GameTag.RARITY]   # rarity


def build(cur, dbf_ids: list[int], vid: int) -> list[dict]:
    if not dbf_ids:
        return []

    tags = common.batch_card_tag(cur, vid, dbf_ids, TAG_IDS)
    names = common.batch_asset_data(cur, vid, dbf_ids)

    rows = []
    for dbf in dbf_ids:
        t = tags.get(dbf, {})
        nm = names.get(dbf, ("", ""))

        rv = t.get(203)
        r_label = common.enum_label("s_rarityNames", rv)

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名称": nm[0] or "",
            "稀有度": common.chip_rarity(r_label),
        })

    return rows
