"""bg_buddies.py — card_view_bg_buddies 的 Python 替代。"""

from . import common
from src.server.infra.game_tag import GameTag

# Hero 侧 tag（种族池、禁用种族、分类）
HERO_TAG_IDS = [
    GameTag.BG_DUOS_EXCLUSIVE, GameTag.BG_DUOS_DISABLED,                # duos_exclusive, duos_disabled
    1591, 1592, 1593, 1594, 1595, 1596,   # 种族池 boolean (12)
    1688, 1845, 2272, 2347, 2630, 3436,
    GameTag.BG_BANNED_RACE_1, GameTag.BG_BANNED_RACE_2, GameTag.BG_BANNED_RACE_3, GameTag.BG_BANNED_RACE_4,    # 禁用种族 enum_set
]


def build(cur, dbf_ids: list[int], vid: int) -> list[dict]:
    if not dbf_ids:
        return []

    # ── 1. 通过 tag 2130 找英雄 ──
    # 英雄的 tag 2130 value = 伙伴 dbf_id
    cur.execute(
        "SELECT dbf_id, value FROM card_tag"
        " WHERE version_id = %s AND tag_id = 2130 AND value = ANY(%s)",
        (vid, dbf_ids),
    )
    hero_map: dict[int, int] = {}          # {buddy_dbf: hero_dbf}
    for r in cur.fetchall():
        hero_map[r[1]] = r[0]

    hero_dbf_ids = list(set(hero_map.values()))

    # ── 2. 英雄 tag ──
    hero_tags = common.batch_card_tag(cur, vid, hero_dbf_ids, HERO_TAG_IDS) if hero_dbf_ids else {}

    # ── 3. 伙伴 tag（含第二种族） ──
    buddy_tag_ids = [GameTag.RACE, GameTag.TECH_LEVEL, GameTag.ATK, GameTag.HEALTH, GameTag.BG_TRIPLE_CARD] + common.secondary_race_tag_ids()
    buddy_tags = common.batch_card_tag(cur, vid, dbf_ids, buddy_tag_ids)

    # ── 4. 名字 ──
    names = common.batch_asset_data(cur, vid, dbf_ids)

    # ── 5. 金卡目标 tag 1471 ──
    triple_targets: list[int] = list(set(
        t.get(1429) for d in dbf_ids
        if (t := buddy_tags.get(d, {})) and t.get(1429)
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

    # ── 6. 卡牌文本 ──
    text_ids = list(set(dbf_ids + triple_targets))
    text_map = common.batch_html_text(cur, vid, text_ids)

    # ── 7. 组装行 ──
    rows = []
    for dbf in dbf_ids:
        bt = buddy_tags.get(dbf, {})
        nm = names.get(dbf, ("", ""))
        hero_dbf = hero_map.get(dbf)
        ht = hero_tags.get(hero_dbf, {}) if hero_dbf else {}

        # 分类 (来自英雄)
        if ht.get(GameTag.BG_DUOS_EXCLUSIVE, 0):
            cat = '<span class="cat-chip cat-duos">duos</span>'
        elif ht.get(GameTag.BG_DUOS_DISABLED, 0):
            cat = '<span class="cat-chip cat-solos">solos</span>'
        else:
            cat = '<span class="cat-chip cat-all">all</span>'

        # 随从类型 (仅 tag 200，PG 不查第二种族)
        race_v = bt.get(200)
        r_label = common.enum_label("s_raceNames", race_v)
        minion_type = common.chip_race(r_label) if r_label else ""

        # 种族池 (来自英雄，用 common 固定顺序)
        race_pool = common.build_race_pool(ht)

        # 禁用种族 (来自英雄)
        banned: list[tuple[str, int, int]] = []
        for tid in common.BANNED_TAG_IDS:
            bv = ht.get(tid, 0) or 0
            if bv > 0:
                bl = common.enum_label("s_raceNames", bv)
                if bl:
                    banned.append((bl, common.race_sort_order(bv), bv))
        banned.sort(key=lambda x: (x[1], x[2]))
        banned_races = "".join(common.chip_race(lbl) for lbl, _, _ in banned)

        # 星级/攻击/生命 (来自伙伴)
        tech = bt.get(GameTag.TECH_LEVEL, 0) or 0
        atk = bt.get(GameTag.ATK, 0) or 0
        hp = bt.get(GameTag.HEALTH, 0) or 0

        # 金卡检查
        triple_val = bt.get(GameTag.BG_TRIPLE_CARD, 0) or 0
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
