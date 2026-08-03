"""bg_anomaly.py — card_view_bg_anomaly 的 Python 替代。"""

from . import common
from src.server.infra.game_tag import GameTag

# 种族池 boolean tag → 标签名（按 card_race.sort_order 排序）
TAG_IDS = (
    list(common.BOUND_LABELS.keys())
    + common.BANNED_TAG_IDS
    + [GameTag.BG_ANOMALY_WEIGHT_HIGH, GameTag.BG_ANOMALY_WEIGHT_LOW]                     # 刷出权重[>6k], 刷出权重[<6k]
)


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

        # 种族池
        pool_chips = []
        for tid, label in common.BOUND_LABELS.items():
            if t.get(tid, 0):
                pool_chips.append(common.chip_race(label))
        race_pool = "".join(pool_chips) if pool_chips else '<span class="rc rc-中立">中立</span>'

        # 禁用种族
        banned: list[tuple[str, int, int]] = []
        for tid in common.BANNED_TAG_IDS:
            bv = t.get(tid, 0) or 0
            if bv > 0:
                bl = common.enum_label("s_raceNames", bv)
                if bl:
                    banned.append((bl, common.race_sort_order(bv), bv))
        banned.sort(key=lambda x: (x[1], x[2]))
        banned_races = "".join(common.chip_race(lbl) for lbl, _, _ in banned)

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名称": nm[0] or "",
            "种族池": race_pool,
            "禁用种族": banned_races,
            "刷出权重[>6k]": t.get(3017),     # 无 tag 留空
            "刷出权重[<6k]": t.get(3059),     # 无 tag 留空
            "描述": texts.get(dbf) or "",
        })

    return rows
