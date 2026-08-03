"""bg_skin.py — card_view_bg_skin 的 Python 替代。

每个战棋皮肤卡 (tag 2039) 关联一个父英雄卡，分类/种族池/禁用种族/
护甲值均来自父英雄。技能及其描述也通过父英雄链路查询。
"""

from . import common
from src.server.infra.game_tag import GameTag

# 皮肤 → 父英雄: tag 2039
# 父英雄 → 各项属性 tags
PARENT_TAG_IDS = [
    GameTag.BG_DUOS_EXCLUSIVE, GameTag.BG_DUOS_DISABLED,                # duos_exclusive, duos_disabled
    # 种族池 boolean（顺序必须与 PG 函数 CONCAT 顺序一致）
    2347, 1688, 1595, 1593, 1592, 1845, 2272, 1594, 1591, 2630, 1596, 3436,
    GameTag.BG_BANNED_RACE_1, GameTag.BG_BANNED_RACE_2, GameTag.BG_BANNED_RACE_3, GameTag.BG_BANNED_RACE_4,    # 禁用种族 enum_set
    GameTag.ARMOR, GameTag.BG_LOW_ARMOR, GameTag.BG_DUOS_ARMOR,           # 护甲值
    GameTag.HERO_POWER, GameTag.BG_HERO_COST, GameTag.BG_SKIN_PARENT,           # 技能卡引用
]

# 种族池顺序必须与 PG 函数中 CONCAT 的 CASE WHEN 顺序完全一致
RACE_POOL_ORDER: list[tuple[int, str]] = [
    (2347, "亡灵"), (1688, "元素"), (1595, "机械"), (1593, "恶魔"),
    (1592, "鱼人"), (1845, "野猪人"), (2272, "纳迦"), (1594, "野兽"),
    (1591, "龙"), (2630, "图腾"), (1596, "海盗"), (3436, "融合怪"),
]


def build(cur, dbf_ids: list[int], vid: int) -> list[dict]:
    if not dbf_ids:
        return []

    # Step 1: 皮肤 → 父英雄 dbf_id (tag 2039)
    skin_to_parent = common.batch_card_tag_map(cur, vid, dbf_ids, 2039)

    # 收集唯一的父英雄 dbf_ids
    parent_ids = list(set(
        v for v in skin_to_parent.values() if v and v > 0
    ))

    # Step 2: 批量查询所有父英雄的 tags
    parent_tags: dict[int, dict[int, int]] = {}
    if parent_ids:
        parent_tags = common.batch_card_tag(cur, vid, parent_ids, PARENT_TAG_IDS)

    # Step 3: 收集技能卡 dbf_ids
    hp_ids: set[int] = set()
    hover_ids: set[int] = set()
    transformed_hero_ids: set[int] = set()

    for pid in parent_ids:
        pt = parent_tags.get(pid, {})
        hp = pt.get(GameTag.HERO_POWER, 0) or 0
        hover = pt.get(GameTag.BG_HERO_COST, 0) or 0
        transformed = pt.get(GameTag.BG_SKIN_PARENT, 0) or 0
        if hp:
            hp_ids.add(hp)
        if hover:
            hover_ids.add(hover)
        if transformed:
            transformed_hero_ids.add(transformed)

    hp_list = list(hp_ids)
    hover_list = list(hover_ids)
    transformed_list = list(transformed_hero_ids)

    # Step 4: 查询英雄技能卡数据 (名称 / 费用 / 描述)
    hp_names = common.batch_asset_data(cur, vid, hp_list)
    hp_texts = common.batch_card_text(cur, vid, hp_list)
    hp_costs = common.batch_card_tag_map(cur, vid, hp_list, 48)

    # Step 5: 查询升级技能卡数据
    hover_names = common.batch_asset_data(cur, vid, hover_list)
    hover_texts = common.batch_card_text(cur, vid, hover_list)
    hover_costs = common.batch_card_tag_map(cur, vid, hover_list, 48)

    # Step 6: 查询变形后英雄的技能卡数据
    #         父英雄 → tag 2153 → 变形英雄 dbf_id → tag 380 → 技能卡 dbf_id
    transformed_hp_map: dict[int, int] = {}
    th_hp_list: list[int] = []
    th_hp_names: dict[int, tuple] = {}
    th_hp_texts: dict[int, str] = {}
    th_hp_costs: dict[int, int] = {}

    if transformed_list:
        transformed_hp_map = common.batch_card_tag_map(cur, vid, transformed_list, 380)
        th_hp_list = list(set(
            v for v in transformed_hp_map.values() if v and v > 0
        ))
    if th_hp_list:
        th_hp_names = common.batch_asset_data(cur, vid, th_hp_list)
        th_hp_texts = common.batch_card_text(cur, vid, th_hp_list)
        th_hp_costs = common.batch_card_tag_map(cur, vid, th_hp_list, 48)

    # Step 7: 皮肤卡本身的名称/guid
    skin_names = common.batch_asset_data(cur, vid, dbf_ids)

    # ── 逐卡组装 ──
    rows = []
    for dbf in dbf_ids:
        pid = skin_to_parent.get(dbf)
        nm = skin_names.get(dbf, ("", ""))

        # 父英雄 tags（可能不存在）
        pt = parent_tags.get(pid, {}) if pid else {}

        # 分类
        if pt.get(GameTag.BG_DUOS_EXCLUSIVE, 0):
            cat = '<span class="cat-chip cat-duos">duos</span>'
        elif pt.get(GameTag.BG_DUOS_DISABLED, 0):
            cat = '<span class="cat-chip cat-solos">solos</span>'
        else:
            cat = '<span class="cat-chip cat-all">all</span>'

        # 种族池（顺序必须与 PG 函数 CONCAT 一致）
        pool_chips = []
        for tid, label in RACE_POOL_ORDER:
            if pt.get(tid, 0):
                pool_chips.append(common.chip_race(label))
        if pool_chips:
            race_pool = "".join(pool_chips)
        else:
            race_pool = '<span class="rc rc-中立">中立</span>'

        # 禁用种族
        banned: list[tuple[str, int, int]] = []
        for tid in common.BANNED_TAG_IDS:
            bv = pt.get(tid, 0) or 0
            if bv > 0:
                bl = common.enum_label("s_raceNames", bv)
                if bl:
                    banned.append((bl, common.race_sort_order(bv), bv))
        banned.sort(key=lambda x: (x[1], x[2]))
        banned_races = "".join(common.chip_race(lbl) for lbl, _, _ in banned)

        # 护甲
        armor = pt.get(GameTag.ARMOR, 0) or 0
        low_armor = pt.get(GameTag.BG_LOW_ARMOR, 0) or 0
        duos_armor = pt.get(GameTag.BG_DUOS_ARMOR, 0) or 0

        # 英雄技能
        hp_id = pt.get(GameTag.HERO_POWER, 0) or 0
        hp_name = (hp_names.get(hp_id) or ("", ""))[0] or ""
        hp_cost = hp_costs.get(hp_id, 0) or 0
        hp_text = hp_texts.get(hp_id, "") or ""

        # 描述: 技能文本 + （可选）升级/变形后技能
        desc = hp_text
        hover_id = pt.get(GameTag.BG_HERO_COST, 0) or 0
        transformed_hero = pt.get(GameTag.BG_SKIN_PARENT, 0) or 0

        if hover_id:
            hover_name = (hover_names.get(hover_id) or ("", ""))[0] or ""
            hover_cost_val = hover_costs.get(hover_id, 0) or 0
            hover_text_val = hover_texts.get(hover_id, "") or ""
            desc += f"\n{hover_name} / {hover_cost_val}费 / {hover_text_val}"
        elif transformed_hero:
            th_hp_id = transformed_hp_map.get(transformed_hero, 0) or 0
            if th_hp_id:
                th_name = (th_hp_names.get(th_hp_id) or ("", ""))[0] or ""
                th_cost = th_hp_costs.get(th_hp_id, 0) or 0
                th_text = th_hp_texts.get(th_hp_id, "") or ""
                desc += f"\n{th_name} / {th_cost}费 / {th_text}"

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名称": nm[0] or "",
            "分类": cat,
            "种族池": race_pool,
            "禁用种族": banned_races,
            "护甲[>6k]": armor,
            "护甲[<6k]": low_armor,
            "护甲[duos]": duos_armor,
            "技能": hp_name,
            "费用": hp_cost,
            "描述": desc,
        })

    return rows
