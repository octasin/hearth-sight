"""bg_minions.py — card_view_bg_minions 的 Python 替代。"""

from . import common


TAG_IDS = [
    3166, 3167,                # duos_exclusive, duos_disabled
    200,                        # race
    1591, 1592, 1593, 1594, 1595, 1596,   # 种族池 boolean (12)
    1688, 1845, 2272, 2347, 2630, 3436,
    2703, 3131, 3132, 3133,    # 禁用种族 enum_set
    1440, 47, 45,              # tech_level, atk, health
    1429, 1471,                # 金卡 (triple, base)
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

    # 金卡目标卡上的 tag 1471
    triple_targets: list[int] = list(set(
        t.get(1429) for d in dbf_ids
        if (t := tags.get(d, {})) and t.get(1429)
    ))
    triple_tags: dict[int, dict[int, int]] = {}
    if triple_targets:
        cur.execute(
            "SELECT dbf_id, tag_id, value FROM card_tag"
            " WHERE version_id = %s AND dbf_id = ANY(%s) AND tag_id = 1471",
            (vid, triple_targets),
        )
        for r in cur.fetchall():
            triple_tags.setdefault(r[0], {})[r[1]] = r[2]

    # 卡牌文本（自身 + 金卡目标）
    text_ids = list(set(dbf_ids + triple_targets))
    cur.execute(
        "SELECT dbf_id, (plain_text).\"zhCN\" FROM card_text"
        " WHERE version_id = %s AND dbf_id = ANY(%s)",
        (vid, text_ids),
    )
    text_map = {r[0]: r[1] or "" for r in cur.fetchall()}

    rows = []
    for dbf in dbf_ids:
        t = tags.get(dbf, {})
        nm = names.get(dbf, ("", ""))

        # 分类
        if t.get(3166, 0):
            cat = '<span class="cat-chip cat-duos">duos</span>'
        elif t.get(3167, 0):
            cat = '<span class="cat-chip cat-solos">solos</span>'
        else:
            cat = '<span class="cat-chip cat-all">all</span>'

        # 随从类型（主种族 + 第二种族）
        race_v = t.get(200)
        race_chips: list[tuple[str, int, int, int]] = []
        rl = common.enum_label("s_raceNames", race_v)
        if rl and race_v and race_v > 0:
            race_chips.append((rl, 0, common.race_sort_order(race_v), race_v))
        for srid in common.secondary_race_tag_ids():
            sv = t.get(srid, 0) or 0
            if sv > 0:
                sl = common.enum_label("s_raceNames", sv)
                if sl:
                    race_chips.append((sl, 0, common.race_sort_order(sv), sv))
        race_chips.sort(key=lambda x: (x[1], x[2], x[3]))
        minion_type = "".join(common.chip_race(lbl) for lbl, _, _, _ in race_chips)

        # 种族池
        race_pool = common.build_race_pool(t)

        # 禁用种族
        banned: list[tuple[str, int, int]] = []
        for tid in (2703, 3131, 3132, 3133):
            bv = t.get(tid, 0) or 0
            if bv > 0:
                bl = common.enum_label("s_raceNames", bv)
                if bl:
                    banned.append((bl, common.race_sort_order(bv), bv))
        banned.sort(key=lambda x: (x[1], x[2]))
        banned_races = "".join(common.chip_race(lbl) for lbl, _, _ in banned)

        tech = t.get(1440, 0) or 0
        atk = t.get(47, 0) or 0
        hp = t.get(45, 0) or 0

        # 金卡检查：查三连目标卡的 tag 1471 是否指回当前卡
        triple_val = t.get(1429, 0) or 0
        if not triple_val:
            golden_check = "无金卡"
        elif triple_tags.get(triple_val, {}).get(1471) == dbf:
            golden_check = ""
        else:
            golden_check = "\U0001f6ab"

        golden_text = text_map.get(triple_val) if triple_val else None

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名字": nm[0] or "",
            "分类": cat,
            "随从类型": minion_type,
            "种族池": race_pool,
            "禁用种族": banned_races,
            "星级": tech,
            "攻击": atk,
            "生命": hp,
            "金卡检查": golden_check,
            "卡牌描述": text_map.get(dbf) or "",
            "金卡描述": golden_text or "",
        })

    return rows
