"""bg_minions.py — card_view_bg_minions 的 Python 替代。"""

from . import common
from src.server.infra.game_tag import GameTag


TIER_DEFAULTS = {1: 16, 2: 15, 3: 13, 4: 11, 5: 9, 6: 7, 7: 5}

TAG_IDS = [
    GameTag.BG_DUOS_EXCLUSIVE, GameTag.BG_DUOS_DISABLED,                # duos_exclusive, duos_disabled
    GameTag.RACE,                        # race
    1591, 1592, 1593, 1594, 1595, 1596,   # 种族池 boolean (12)
    1688, 1845, 2272, 2347, 2630, 3436,
    GameTag.BG_BANNED_RACE_1, GameTag.BG_BANNED_RACE_2, GameTag.BG_BANNED_RACE_3, GameTag.BG_BANNED_RACE_4,    # 禁用种族 enum_set
    GameTag.TECH_LEVEL, GameTag.ATK, GameTag.HEALTH,              # tech_level, atk, health
    GameTag.BG_TRIPLE_CARD, GameTag.BG_TRIPLE_TARGET,                # 金卡 (triple, base)
    3164,                                                               # 酒馆份数覆盖
]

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
    text_map = common.batch_html_text(cur, vid, text_ids)

    rows = []
    for dbf in dbf_ids:
        t = tags.get(dbf, {})
        nm = names.get(dbf, ("", ""))

        # 分类
        if t.get(GameTag.BG_DUOS_EXCLUSIVE, 0):
            cat = '<span class="cat-chip cat-duos">duos</span>'
        elif t.get(GameTag.BG_DUOS_DISABLED, 0):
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
        for tid in common.BANNED_TAG_IDS:
            bv = t.get(tid, 0) or 0
            if bv > 0:
                bl = common.enum_label("s_raceNames", bv)
                if bl:
                    banned.append((bl, common.race_sort_order(bv), bv))
        banned.sort(key=lambda x: (x[1], x[2]))
        banned_races = "".join(common.chip_race(lbl) for lbl, _, _ in banned)

        tech = t.get(GameTag.TECH_LEVEL, 0) or 0

        # 酒馆份数：默认按星级，有 3164 则覆盖
        tier_default = TIER_DEFAULTS.get(tech, 0)
        override_3164 = t.get(3164)
        if override_3164 is not None:
            pool_copy = f'<span class="bc-override">{override_3164}</span>'
        elif tier_default:
            pool_copy = str(tier_default)
        else:
            pool_copy = ""

        atk = t.get(GameTag.ATK, 0) or 0
        hp = t.get(GameTag.HEALTH, 0) or 0

        # 金卡检查：查三连目标卡的 tag 1471 是否指回当前卡
        triple_val = t.get(GameTag.BG_TRIPLE_CARD, 0) or 0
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
            "酒馆份数": pool_copy,
            "星级": tech,
            "攻击": atk,
            "生命": hp,
            "金卡检查": golden_check,
            "卡牌描述": text_map.get(dbf) or "",
            "金卡描述": golden_text or "",
        })

    return rows
