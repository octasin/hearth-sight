"""bg_dark_gift.py — card_view_bg_dark_gift 的 Python 替代。

返回 (rows, turn_columns) — rows 含动态回合列的 HTML 指示器，
turn_columns 为动态生成的列定义，由 table_search 拼入响应。
"""

from . import common
from src.server.infra.game_tag import GameTag

# 种族池 + 禁用种族 + 分类 + 黑暗之赐最小/最大回合数
_TAG_IDS = (
    common.pool_race_tag_ids()
    + [GameTag.CARD_TYPE, 4853, 4854, 4856]
)


def build(cur, dbf_ids: list[int], vid: int) -> tuple[list[dict], list[dict]]:
    """返回 (rows, turn_columns)。rows 的 key 含动态 turn_N 列。"""
    if not dbf_ids:
        return [], []

    # 回合范围 — 从所有黑暗之赐池卡牌中动态计算
    cur.execute("""
        SELECT MIN(v3.value),
               GREATEST(COALESCE(MAX(v4.value), 0), MAX(v3.value))
        FROM card_tag v3
        LEFT JOIN card_tag v4 ON v4.dbf_id = v3.dbf_id
            AND v4.version_id = v3.version_id AND v4.tag_id = 4854
        WHERE v3.tag_id = 4853 AND v3.version_id = %s
          AND EXISTS (
            SELECT 1 FROM card_tag p
            WHERE p.dbf_id = v3.dbf_id AND p.version_id = v3.version_id
              AND p.tag_id = 4855 AND p.value = 1
          )
    """, (vid,))
    row = cur.fetchone()
    start_turn = row[0] if (row and row[0] is not None) else 0
    end_turn = row[1] if row and row[1] else start_turn
    turns = list(range(start_turn, end_turn + 1))

    tags = common.batch_card_tag(cur, vid, dbf_ids, _TAG_IDS)
    names = common.batch_asset_data(cur, vid, dbf_ids)
    texts = common.batch_card_text(cur, vid, dbf_ids)

    rows = []
    for dbf in dbf_ids:
        t = tags.get(dbf, {})
        nm = names.get(dbf, ("", ""))

        min_turn = t.get(4853)
        max_turn = t.get(4854)  # None = 无上限


        row_data = {
            "dbf_id": dbf,
            "guid": nm[1] or "",
            "名字": nm[0] or "",
            "分类": common.chip_ct(common.enum_label("s_cardType", t.get(GameTag.CARD_TYPE))),
            "种族池": common.build_race_pool(t),
            "刷出权重": t.get(4856) or "",
            "描述": texts.get(dbf) or "",
        }

        min_t = min_turn if min_turn is not None else 0
        for turn in turns:
            if min_t <= turn and (max_turn is None or turn <= max_turn):
                row_data[f"turn_{turn}"] = '<span class="turn-dot on"></span>'
            else:
                row_data[f"turn_{turn}"] = '<span class="turn-dot"></span>'

        # ∞ 列 — 无上限（4854 缺失）即点亮。不要求 4853 在场：
        # #132279 鹰身人之爪 4853/4854 双缺 = 无任何回合限制，同样无限
        # （2026-08-25 修复：旧条件 `and min_turn is not None` 把它挡在 ∞ 外）
        has_inf = max_turn is None
        row_data["inf"] = '<span class="turn-inf">∞</span>' if has_inf else ""

        # compare 三态渲染用的机器可读范围（min/max None = 无下/上限；
        # search 路径不消费此键——列配置未声明即不显示）
        row_data["turn_range"] = {"min": min_turn, "max": max_turn}

        rows.append(row_data)

    # 动态列定义
    turn_columns = [
        {"key": f"turn_{t}", "label": str(t), "width": "28px", "align": "center", "html": True}
        for t in turns
    ]
    turn_columns.append(
        {"key": "inf", "label": "∞", "width": "28px", "align": "center", "html": True}
    )

    return rows, turn_columns
