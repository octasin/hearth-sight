"""common.py — 共享基础设施：缓存加载、batch 查询工具、HTML chip 辅助。

每个 table view 文件 import 此模块，调用 load_caches() 初始化后即可使用
batch 查询函数 + enum 标签函数。

约定：每个 view 文件导出一个 `build(cur, dbf_ids, vid) -> list[dict]` 函数。
"""

from typing import Any

from src.server.infra.game_tag import GameTag

# ── 缓存（模块级单例，由 load_caches 初始化） ──

_enum_labels: dict[str, dict[int, str]] = {}
_race_info: dict[int, dict] = {}        # race_id → {tag_id, sort_order}
_second_race_tag_ids: list[int] = []    # card_race 中 tag_id ≠ 200 的
_pool_entries: list[tuple[int, int, int]] = []  # [(subset_tag_id, race_id, sort_order)] 游戏序
_cached: bool = False


def load_caches(cur) -> None:
    """初始化所有内存缓存（idempotent）。每个 test 开始前调用一次。"""
    global _cached
    if _cached:
        return

    # card_race
    cur.execute("SELECT race_id, tag_id, sort_order FROM card_race")
    for row in cur.fetchall():
        _race_info[row[0]] = {"tag_id": row[1], "sort_order": row[2]}

    _second_race_tag_ids.clear()
    _second_race_tag_ids.extend(
        v["tag_id"] for v in _race_info.values() if v["tag_id"] != 200
    )

    # bacon_subset_race（BACON_SUBSET_* → race_id，带 card_race sort_order）
    cur.execute("""
        SELECT bsr.subset_tag_id, bsr.race_id, COALESCE(cr.sort_order, 999)
        FROM bacon_subset_race bsr
        LEFT JOIN card_race cr ON cr.race_id = bsr.race_id
        ORDER BY COALESCE(cr.sort_order, 999), bsr.race_id
    """)
    _pool_entries.clear()
    _pool_entries.extend((int(r[0]), int(r[1]), int(r[2])) for r in cur.fetchall())

    # tag_enum
    cur.execute("""SELECT variant, value, label ->> 'zhCN'
                   FROM tag_enum WHERE label ->> 'zhCN' IS NOT NULL""")
    for row in cur.fetchall():
        _enum_labels.setdefault(row[0], {})[row[1]] = row[2]

    _cached = True


# ── 标签查询 ──

def enum_label(variant: str, value: int | None) -> str:
    if value is None:
        return ""
    return _enum_labels.get(variant, {}).get(value, "")


def race_sort_order(race_id: int) -> int:
    return _race_info.get(race_id, {}).get("sort_order", 999)


def secondary_race_tag_ids() -> list[int]:
    return list(_second_race_tag_ids)


# ── Batch 查询 ──

def batch_card_tag(cur, vid: int, dbf_ids: list[int], tag_ids: list[int]) -> dict[int, dict[int, int]]:
    """返回 {dbf_id: {tag_id: value}}。"""
    if not dbf_ids or not tag_ids:
        return {}
    cur.execute(
        "SELECT dbf_id, tag_id, value FROM card_tag"
        " WHERE version_id = %s AND dbf_id = ANY(%s) AND tag_id = ANY(%s)",
        (vid, dbf_ids, tag_ids),
    )
    result: dict[int, dict[int, int]] = {}
    for r in cur.fetchall():
        result.setdefault(r[0], {})[r[1]] = r[2]
    return result


def batch_card_tag_map(cur, vid: int, dbf_ids: list[int], tag_id: int) -> dict[int, int | None]:
    """返回 {dbf_id: value} 单个 tag_id 的映射。"""
    if not dbf_ids:
        return {}
    cur.execute(
        "SELECT dbf_id, value FROM card_tag"
        " WHERE version_id = %s AND dbf_id = ANY(%s) AND tag_id = %s",
        (vid, dbf_ids, tag_id),
    )
    return {r[0]: r[1] for r in cur.fetchall()}


def batch_asset_data(cur, vid: int, dbf_ids: list[int]) -> dict[int, tuple[str | None, str | None]]:
    """返回 {dbf_id: (name_zhCN, guid)}。"""
    if not dbf_ids:
        return {}
    cur.execute(
        "SELECT m_id, (m_name).\"zhCN\", m_noteminiguid"
        " FROM card_asset_data WHERE version_id = %s AND m_id = ANY(%s)",
        (vid, dbf_ids),
    )
    return {r[0]: (r[1], r[2]) for r in cur.fetchall()}


def batch_card_set(cur, vid: int, dbf_ids: list[int]) -> dict[int, int | None]:
    """返回 {dbf_id: set_id}。"""
    if not dbf_ids:
        return {}
    cur.execute(
        "SELECT dbf_id, set_id FROM card_set"
        " WHERE version_id = %s AND dbf_id = ANY(%s)",
        (vid, dbf_ids),
    )
    return {r[0]: r[1] for r in cur.fetchall()}


def batch_card_text(cur, vid: int, dbf_ids: list[int]) -> dict[int, str]:
    """返回 {dbf_id: plain_text_zhCN}。"""
    if not dbf_ids:
        return {}
    cur.execute(
        "SELECT dbf_id, (plain_text).\"zhCN\" FROM card_text"
        " WHERE version_id = %s AND dbf_id = ANY(%s)",
        (vid, dbf_ids),
    )
    return {r[0]: r[1] or "" for r in cur.fetchall()}


def batch_html_text(cur, vid: int, dbf_ids: list[int]) -> dict[int, str]:
    """返回 {dbf_id: html_text_zhCN}。"""
    if not dbf_ids:
        return {}
    cur.execute(
        "SELECT dbf_id, (html_text).\"zhCN\" FROM card_text"
        " WHERE version_id = %s AND dbf_id = ANY(%s)",
        (vid, dbf_ids),
    )
    return {r[0]: r[1] or "" for r in cur.fetchall()}


# ── HTML chip 构造 ──

def chip_ct(label: str) -> str:
    return f'<span class="ct-chip ct-{label}">{label}</span>' if label else ""


def chip_rarity(label: str) -> str:
    return f'<span class="rarity-chip rarity-{label}">{label}</span>' if label else ""


def chip_class(label: str) -> str:
    return f'<span class="class-chip class-{label}">{label}</span>' if label else ""


def chip_race(label: str) -> str:
    return f'<span class="rc rc-{label}">{label}</span>' if label else ""


def chip_spell_school(label: str) -> str:
    return f'<span class="ss-chip ss-{label}">{label}</span>' if label else ""


# ── 种族池（bacon_subset_race 表驱动，游戏序；德莱尼式新种族自动跟进） ──

BANNED_TAG_IDS: list[int] = [
    GameTag.BG_BANNED_RACE_1, GameTag.BG_BANNED_RACE_2,
    GameTag.BG_BANNED_RACE_3, GameTag.BG_BANNED_RACE_4,
]


def pool_race_tag_ids() -> list[int]:
    """全部种族绑定 subset tag id（游戏序）。"""
    return [tid for tid, _, _ in _pool_entries]


def build_race_pool(tags: dict[int, int]) -> str:
    """按游戏序构建种族池 HTML。空则返回中立。

    标签用 s_raceNamesBattlegrounds（race_id 26 显示"融合怪"）。
    """
    chips = [
        chip_race(enum_label("s_raceNamesBattlegrounds", race_id))
        for tid, race_id, _ in _pool_entries
        if tags.get(tid, 0)
        and enum_label("s_raceNamesBattlegrounds", race_id)
    ]
    return "".join(chips) if chips else '<span class="rc rc-中立">中立</span>'
