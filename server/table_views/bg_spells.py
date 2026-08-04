"""bg_spells.py — card_view_bg_spells 的 Python 替代。"""

from . import common
from src.server.infra.game_tag import GameTag

SPELL_TIER_DEFAULTS = {1: 5, 2: 7, 3: 9, 4: 11, 5: 9, 6: 7, 7: 5}

TAG_IDS = [
    GameTag.BG_DUOS_EXCLUSIVE, GameTag.BG_DUOS_DISABLED,                 # 分类：duos_exclusive / duos_disabled
    GameTag.TECH_LEVEL, GameTag.COST,                   # 星级, 费用
    1591, 1592, 1593, 1594, 1595, 1596,   # 种族池 boolean (12)
    1688, 1845, 2272, 2347, 2630, 3436,
    GameTag.BG_BANNED_RACE_1, GameTag.BG_BANNED_RACE_2, GameTag.BG_BANNED_RACE_3, GameTag.BG_BANNED_RACE_4,    # 禁用种族池 enum_set
    3164,                                                               # 酒馆份数覆盖
]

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
        if t.get(GameTag.BG_DUOS_EXCLUSIVE, 0):
            cat = '<span class="cat-chip cat-duos">duos</span>'
        elif t.get(GameTag.BG_DUOS_DISABLED, 0):
            cat = '<span class="cat-chip cat-solos">solos</span>'
        else:
            cat = '<span class="cat-chip cat-all">all</span>'

        # ── 种族池 ──
        pool_chips = []
        for tid, label in common.BOUND_LABELS.items():
            if t.get(tid, 0):
                pool_chips.append(common.chip_race(label))
        race_pool = "".join(pool_chips) if pool_chips else '<span class="rc rc-中立">中立</span>'

        # ── 禁用种族池 ──
        banned: list[tuple[str, int, int]] = []
        for tid in common.BANNED_TAG_IDS:
            bv = t.get(tid, 0) or 0
            if bv > 0:
                bl = common.enum_label("s_raceNames", bv)
                if bl:
                    banned.append((bl, common.race_sort_order(bv), bv))
        banned.sort(key=lambda x: (x[1], x[2]))
        banned_str = "".join(common.chip_race(lbl) for lbl, _, _ in banned)

        tech = t.get(GameTag.TECH_LEVEL, 0) or 0

        # 份数：默认按星级，有 3164 则覆盖
        tier_default = SPELL_TIER_DEFAULTS.get(tech, 0)
        override_3164 = t.get(3164)
        if override_3164 is not None:
            pool_copy = f'<span class="bc-override">{override_3164}</span>'
        elif tier_default:
            pool_copy = str(tier_default)
        else:
            pool_copy = ""

        cost = t.get(GameTag.COST, 0) or 0

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名字": nm[0] or "",
            "分类": cat,
            "种族池": race_pool,
            "禁用种族池": banned_str,
            "份数": pool_copy,
            "星级": tech,
            "费用": cost,
            "描述": texts.get(dbf) or "",
        })

    return rows
