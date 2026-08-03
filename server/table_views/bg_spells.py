"""bg_spells.py — card_view_bg_spells 的 Python 替代。"""

from . import common

TAG_IDS = [
    3166, 3167,                 # 分类：duos_exclusive / duos_disabled
    1440, 48,                   # 星级, 费用
    1591, 1592, 1593, 1594, 1595, 1596,   # 种族池 boolean (12)
    1688, 1845, 2272, 2347, 2630, 3436,
    2703, 3131, 3132, 3133,    # 禁用种族池 enum_set
]

BOUND_LABELS = {
    1591: "龙", 1592: "鱼人", 1593: "恶魔", 1594: "野兽",
    1595: "机械", 1596: "海盗", 1688: "元素", 1845: "野猪人",
    2272: "纳迦", 2347: "亡灵", 2630: "图腾", 3436: "融合怪",
}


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

        # ── 分类: 3166=双打专属, 3167=双打禁用 ──
        if t.get(3166, 0):
            cat = '<span class="cat-chip cat-duos">duos</span>'
        elif t.get(3167, 0):
            cat = '<span class="cat-chip cat-solos">solos</span>'
        else:
            cat = '<span class="cat-chip cat-all">all</span>'

        # ── 种族池 ──
        pool_chips = []
        for tid, label in BOUND_LABELS.items():
            if t.get(tid, 0):
                pool_chips.append(common.chip_race(label))
        race_pool = "".join(pool_chips) if pool_chips else '<span class="rc rc-中立">中立</span>'

        # ── 禁用种族池 ──
        banned: list[tuple[str, int, int]] = []
        for tid in (2703, 3131, 3132, 3133):
            bv = t.get(tid, 0) or 0
            if bv > 0:
                bl = common.enum_label("s_raceNames", bv)
                if bl:
                    banned.append((bl, common.race_sort_order(bv), bv))
        banned.sort(key=lambda x: (x[1], x[2]))
        banned_str = "".join(common.chip_race(lbl) for lbl, _, _ in banned)

        tech = t.get(1440, 0) or 0
        cost = t.get(48, 0) or 0

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名字": nm[0] or "",
            "分类": cat,
            "种族池": race_pool,
            "禁用种族池": banned_str,
            "星级": tech,
            "费用": cost,
            "描述": texts.get(dbf) or "",
        })

    return rows
