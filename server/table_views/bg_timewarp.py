"""bg_timewarp.py — card_view_bg_timewarp 的 Python 替代。"""

from . import common

TAG_IDS = [
    4466, 4467,                 # 类型：小型 / 大型
    4462,                        # 转型
    1440, 47, 45, 48,           # tech_level, atk, health, cost
    202, 200,                    # 卡牌类型, 随从类型
    4479,                        # 刷出权重
    1591, 1592, 1593, 1594, 1595, 1596,   # 种族池 boolean (12)
    1688, 1845, 2272, 2347, 2630, 3436,
    2703, 3131, 3132, 3133,    # 禁用种族 enum_set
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

        # ── 类型: 4466=小型, 4467=大型 ──
        is_small = t.get(4466, 0) or 0
        is_large = t.get(4467, 0) or 0
        type_parts = []
        if is_small and is_large:
            type_parts.append('<span class="type-chip type-small">小型</span>')
            type_parts.append('<span class="type-chip type-large">大型</span>')
        elif is_small:
            type_parts.append('<span class="type-chip type-small">小型</span>')
        elif is_large:
            type_parts.append('<span class="type-chip type-large">大型</span>')
        type_str = "".join(type_parts)

        # ── 转型: 4462 ──
        transform_str = (
            '<span class="sub-chip sub-transform">转型</span>'
            if (t.get(4462, 0) or 0)
            else ""
        )

        # ── 属性值: 1440=星级, 48=费用, 47=攻击, 45=生命 ──
        tech = t.get(1440, 0) or 0
        cost = t.get(48, 0) or 0
        atk = t.get(47, 0) or 0
        hp = t.get(45, 0) or 0
        if atk > 0 or hp > 0:
            stat_str = f"{tech}星{cost}费{atk}攻{hp}血"
        else:
            stat_str = f"{tech}星{cost}费"

        # ── 卡牌类型: tag 202 → enum_label("s_cardTypeNames") ──
        card_type_v = t.get(202, 0) or 0
        if card_type_v:
            ct_label = common.enum_label("s_cardTypeNames", card_type_v)
            card_type_str = (
                f'<span class="ctype-chip ctype-t{card_type_v}">{ct_label or "?"}</span>'
            )
        else:
            card_type_str = ""

        # ── 随从类型: tag 200 → enum_label("s_raceNames") ──
        race_v = t.get(200)
        race_label = common.enum_label("s_raceNames", race_v)
        minion_type_str = common.chip_race(race_label) if race_label else ""

        # ── 种族池 ──
        pool_chips = []
        for tid, label in BOUND_LABELS.items():
            if t.get(tid, 0):
                pool_chips.append(common.chip_race(label))
        race_pool = "".join(pool_chips) if pool_chips else '<span class="rc rc-中立">中立</span>'

        # ── 禁用种族 ──
        banned: list[tuple[str, int, int]] = []
        for tid in (2703, 3131, 3132, 3133):
            bv = t.get(tid, 0) or 0
            if bv > 0:
                bl = common.enum_label("s_raceNames", bv)
                if bl:
                    banned.append((bl, common.race_sort_order(bv), bv))
        banned.sort(key=lambda x: (x[1], x[2]))
        banned_str = "".join(common.chip_race(lbl) for lbl, _, _ in banned)

        # ── 刷出权重: 4479 ──
        weight = t.get(4479)

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名称": nm[0] or "",
            "类型": type_str,
            "转型": transform_str,
            "属性值": stat_str,
            "费用": cost,
            "卡牌类型": card_type_str,
            "随从类型": minion_type_str,
            "种族池": race_pool,
            "禁用种族": banned_str,
            "刷出权重": weight,
            "描述": texts.get(dbf) or "",
        })

    return rows
