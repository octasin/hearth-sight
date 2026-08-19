"""bg_quests.py — card_view_bg_quests 的 Python 替代。"""

from . import common
from src.server.infra.game_tag import GameTag

# 种族池 boolean tag → 标签名（按 card_race.sort_order 排序）
# ban 列 tag → 列名后缀，按 card_race.sort_order
BAN_COLS = [
    ("ban亡灵", 2652),   # 亡灵 sort 0
    ("ban元素", 2649),   # 元素 sort 1
    ("ban机械", 2646),   # 机械 sort 2
    ("ban恶魔", 2644),   # 恶魔 sort 3
    ("ban鱼人", 2647),   # 鱼人 sort 4
    ("ban野猪人", 2650), # 野猪人 sort 5
    ("ban纳迦", 2651),   # 纳迦 sort 6
    ("ban野兽", 2643),   # 野兽 sort 7
    ("ban龙",   2645),   # 龙 sort 8
    ("ban海盗", 2648),   # 海盗 sort 11
]

TAG_IDS = (
    list(common.BOUND_LABELS.keys())
    + common.BANNED_TAG_IDS
    + [GameTag.BG_QUEST_TRIBE_COEFFICIENT, GameTag.BG_REWARD_COEFFICIENT, GameTag.QUEST_PROGRESS_TOTAL, GameTag.BG_QUEST_BASE_COEFFICIENT]        # 最小值, 最大值, 基础值, 系数
    + [t for _, t in BAN_COLS]       # ban 系数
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

        # ban 系数
        ban_values = {}
        for col_name, tid in BAN_COLS:
            v = t.get(tid)
            ban_values[col_name] = f"{v}%" if v is not None else ""

        rows.append({
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名称": nm[0] or "",
            "种族池": race_pool,
            "禁用种族": banned_races,
            "最小值": t.get(2674),        # 无 tag 留空
            "最大值": t.get(2795),        # 无 tag 留空
            "基础值": t.get(GameTag.QUEST_PROGRESS_TOTAL, 0) or 0,
            "系数": f'{t[GameTag.BG_QUEST_BASE_COEFFICIENT]}%' if t.get(2642) is not None else "",
            **ban_values,
            "描述": texts.get(dbf) or "",
        })

    return rows
