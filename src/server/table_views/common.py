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

    # tag_enum
    cur.execute("""SELECT variant, value, (label ->> 'zhCN')
                   FROM tag_enum WHERE (label ->> 'zhCN') IS NOT NULL""")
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


# ── 种族池固定顺序（与 PG CONCAT 硬编码顺序一致） ──

BOUND_LABELS_ORDER: list[tuple[int, str]] = [
    (2347, "亡灵"),
    (1688, "元素"),
    (1595, "机械"),
    (1593, "恶魔"),
    (1592, "鱼人"),
    (1845, "野猪人"),
    (2272, "纳迦"),
    (1594, "野兽"),
    (1591, "龙"),
    (2630, "图腾"),
    (1596, "海盗"),
    (3436, "融合怪"),
]

BOUND_LABELS: dict[int, str] = dict(BOUND_LABELS_ORDER)

BANNED_TAG_IDS: list[int] = [
    GameTag.BG_BANNED_RACE_1, GameTag.BG_BANNED_RACE_2,
    GameTag.BG_BANNED_RACE_3, GameTag.BG_BANNED_RACE_4,
]


def build_race_pool(tags: dict[int, int]) -> str:
    """按 PG 固定顺序构建种族池 HTML。空则返回中立。"""
    chips = [chip_race(label) for tid, label in BOUND_LABELS_ORDER if tags.get(tid, 0)]
    return "".join(chips) if chips else '<span class="rc rc-中立">中立</span>'
