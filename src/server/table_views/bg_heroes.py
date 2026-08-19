"""bg_heroes.py — card_view_bg_heroes 的 Python 替代。"""

from . import common
from src.server.infra.game_tag import GameTag


TAG_IDS = [
    GameTag.BG_DUOS_EXCLUSIVE, GameTag.BG_DUOS_DISABLED,                # duos_exclusive, duos_disabled
    1591, 1592, 1593, 1594, 1595, 1596,   # 种族池 boolean (12)
    1688, 1845, 2272, 2347, 2630, 3436,
    GameTag.BG_BANNED_RACE_1, GameTag.BG_BANNED_RACE_2, GameTag.BG_BANNED_RACE_3, GameTag.BG_BANNED_RACE_4,    # 禁用种族 enum_set
    GameTag.ARMOR, GameTag.BG_LOW_ARMOR, GameTag.BG_DUOS_ARMOR,           # 护甲
    GameTag.HERO_POWER,                       # 英雄技能 tag
    GameTag.BG_HERO_COST,                      # 升级技能 tag
    GameTag.BG_SKIN_PARENT,                      # 变形英雄 tag
]

def build(cur, dbf_ids: list[int], vid: int) -> list[dict]:
    if not dbf_ids:
        return []

    tags = common.batch_card_tag(cur, vid, dbf_ids, TAG_IDS)
    names = common.batch_asset_data(cur, vid, dbf_ids)

    # 收集二级查询目标：
    # - tag 380 → 英雄技能牌 dbf_id
    # - tag 1078 → 升级英雄技能牌 dbf_id
    # - tag 2153 → 变形后英雄 dbf_id（需再查其 tag 380）
    hp_dbf_ids: set[int] = set()
    upgraded_hp_ids: set[int] = set()
    transformed_hero_ids: set[int] = set()

    for dbf in dbf_ids:
        t = tags.get(dbf, {})
        if t.get(380):
            hp_dbf_ids.add(t[GameTag.HERO_POWER])
        if t.get(1078):
            upgraded_hp_ids.add(t[GameTag.BG_HERO_COST])
        if t.get(2153):
            transformed_hero_ids.add(t[GameTag.BG_SKIN_PARENT])

    # 查变形英雄的 tag 380 → 变形英雄技能牌 dbf_id
    transformed_hp_map: dict[int, int] = {}
    if transformed_hero_ids:
        cur.execute(
            "SELECT dbf_id, value FROM card_tag"
            " WHERE version_id = %s AND dbf_id = ANY(%s) AND tag_id = 380",
            (vid, list(transformed_hero_ids)),
        )
        transformed_hp_map = {r[0]: r[1] for r in cur.fetchall()}

    transformed_hp_ids = set(transformed_hp_map.values())

    # 所有技能牌 dbf_id，去重后批量查询
    all_hp_card_ids = list(hp_dbf_ids | upgraded_hp_ids | transformed_hp_ids)

    hp_asset = common.batch_asset_data(cur, vid, all_hp_card_ids) if all_hp_card_ids else {}
    hp_texts = common.batch_card_text(cur, vid, all_hp_card_ids) if all_hp_card_ids else {}

    # 技能牌费用 — tag 48
    hp_costs: dict[int, int] = {}
    if all_hp_card_ids:
        cur.execute(
            "SELECT dbf_id, value FROM card_tag"
            " WHERE version_id = %s AND dbf_id = ANY(%s) AND tag_id = 48",
            (vid, all_hp_card_ids),
        )
        hp_costs = {r[0]: r[1] for r in cur.fetchall()}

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

        # 种族池（用 common 固定顺序，与 PG CONCAT 硬编码一致）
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

        # 护甲
        armor_6k = t.get(GameTag.ARMOR, 0) or 0
        armor_low = t.get(GameTag.BG_LOW_ARMOR, 0) or 0
        armor_duos = t.get(GameTag.BG_DUOS_ARMOR, 0) or 0

        # 英雄技能
        hp_id = t.get(GameTag.HERO_POWER, 0) or 0
        hp_name = hp_asset.get(hp_id, ("", ""))[0] or ""
        hp_cost = hp_costs.get(hp_id, 0) or 0
        hp_text = hp_texts.get(hp_id, "")

        # 描述：技能描述 + 升级/变形技能
        desc_parts = [hp_text]

        upgraded_id = t.get(GameTag.BG_HERO_COST, 0) or 0
        if upgraded_id:
            up_name = hp_asset.get(upgraded_id, ("", ""))[0] or ""
            up_cost = hp_costs.get(upgraded_id, 0) or 0
            up_text = hp_texts.get(upgraded_id, "")
            desc_parts.append(f"{up_name} / {up_cost}费 / {up_text}")
        else:
            th_id = t.get(GameTag.BG_SKIN_PARENT, 0) or 0
            if th_id and th_id in transformed_hp_map:
                th_hp_id = transformed_hp_map[th_id]
                th_name = hp_asset.get(th_hp_id, ("", ""))[0] or ""
                th_cost = hp_costs.get(th_hp_id, 0) or 0
                th_text = hp_texts.get(th_hp_id, "")
                desc_parts.append(f"{th_name} / {th_cost}费 / {th_text}")

        description = "\n".join(desc_parts)

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名称": nm[0] or "",
            "分类": cat,
            "种族池": race_pool,
            "禁用种族": banned_races,
            "护甲[>6k]": armor_6k,
            "护甲[<6k]": armor_low,
            "护甲[duos]": armor_duos,
            "技能": hp_name,
            "费用": hp_cost,
            "描述": description,
        })

    return rows
