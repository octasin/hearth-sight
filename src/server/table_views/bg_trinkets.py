"""bg_trinkets.py — card_view_bg_trinkets 的 Python 替代。"""

from . import common
from src.server.infra.game_tag import GameTag

# 种族池 boolean tag → 标签名（按 card_race.sort_order 排序）
TAG_IDS = (
    list(common.BOUND_LABELS.keys())
    + common.BANNED_TAG_IDS
    + [GameTag.SPELL_SCHOOL, GameTag.BG_TRINKET_WEIGHT, GameTag.BG_TRINKET_POOL, GameTag.BG_LESSER_TRINKET_POOL, GameTag.BG_GREATER_TRINKET_POOL]   # 类型, 子类型(3), 刷出权重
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

        # 类型: tag 1635 → spell school enum → chip
        type_label = common.enum_label("s_spellSchoolNames", t.get(1635))
        if type_label == "小型":
            type_chip = '<span class="type-chip type-small">小型</span>'
        elif type_label == "大型":
            type_chip = '<span class="type-chip type-large">大型</span>'
        else:
            type_chip = ""

        # 子类型: 独立 chip，可重叠
        sub_parts = []
        if t.get(GameTag.BG_TRINKET_WEIGHT, 0):
            sub_parts.append('<span class="sub-chip sub-discount">折扣</span>')
        if t.get(GameTag.BG_TRINKET_POOL, 0):
            sub_parts.append('<span class="sub-chip sub-multi">多种族</span>')
        if t.get(GameTag.BG_LESSER_TRINKET_POOL, 0):
            sub_parts.append('<span class="sub-chip sub-norace">无种族</span>')
        sub_chips = "".join(sub_parts)

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名称": nm[0] or "",
            "种族池": race_pool,
            "禁用种族": banned_races,
            "类型": type_chip,
            "子类型": sub_chips,
            "刷出权重": t.get(3524),       # 无 tag 留空
            "描述": texts.get(dbf) or "",
        })

    return rows
