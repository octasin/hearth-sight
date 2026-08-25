"""compare 枚举层 — 两个版本间卡牌的四桶枚举 + 进程内缓存。

一次算出 added / removed / modified / unchanged 四个 dbf_id 集合（四桶
划分 s_from ∪ s_to 的完全划分），外加物理存在集合 P_from / P_to。同一
(from, to, view) 对只算一次，缓存结果集；翻页与切换瀑布流/表格都复用缓存。
"""

from __future__ import annotations

from typing import Any

from src.infra.pg import connect
from src.server.search.sql_builder import build_where

# 缓存: (from_id, to_id, view_id) -> result dict
_cache: dict[tuple[int, int, str], dict[str, Any]] = {}


def _physical_ids(cur, version_id: int) -> set[int]:
    cur.execute(
        "SELECT m_id FROM card_asset_data WHERE version_id = %s",
        (version_id,),
    )
    return {r[0] for r in cur.fetchall()}


def _visible_ids(cur, view_conditions, version_id: int) -> set[int] | None:
    """该版本满足视图条件的 m_id 集合。

    view_conditions 为空时返回 None（调用方视为 = 物理存在）。
    """
    if not view_conditions:
        return None
    where, joins, params = build_where(view_conditions, version_id)
    join_sql = "\n".join(joins)
    sql = f"SELECT cr.m_id FROM card_asset_data cr {join_sql} WHERE {where}"
    cur.execute(sql, params)
    return {r[0] for r in cur.fetchall()}


def _modified_ids(cur, both_ids: set[int], from_id: int, to_id: int) -> set[int]:
    """both 中四表任一变化的 dbf_id。

    比 origin_value，不算 is_power_keyword / is_reference。所有值比较用
    IS DISTINCT FROM 覆盖 NULL → 值 / 值 → NULL。
    """
    if not both_ids:
        return set()
    both = sorted(both_ids)
    params = {"from": from_id, "to": to_id, "both": both}
    modified: set[int] = set()

    # tag 变化 — COUNT(*)=1 因已限定 both（两边物理存在），只表示该 tag 单侧缺失
    cur.execute(
        """SELECT DISTINCT t.dbf_id FROM card_tag t
           WHERE t.version_id IN (%(from)s, %(to)s) AND t.dbf_id = ANY(%(both)s)
           GROUP BY t.dbf_id, t.tag_id
           HAVING COUNT(*) = 1 OR MIN(t.origin_value) IS DISTINCT FROM MAX(t.origin_value)""",
        params,
    )
    modified.update(r[0] for r in cur.fetchall())

    # set 变化
    cur.execute(
        """SELECT s.dbf_id FROM card_set s
           WHERE s.version_id IN (%(from)s, %(to)s) AND s.dbf_id = ANY(%(both)s)
           GROUP BY s.dbf_id
           HAVING MIN(s.set_id) IS DISTINCT FROM MAX(s.set_id)""",
        params,
    )
    modified.update(r[0] for r in cur.fetchall())

    # text 变化 — zhCN，四个 body 字段 + builder type
    cur.execute(
        """SELECT t.dbf_id FROM card_text t
           WHERE t.version_id IN (%(from)s, %(to)s) AND t.dbf_id = ANY(%(both)s)
           GROUP BY t.dbf_id
           HAVING MIN(t.raw_text ->> 'zhCN') IS DISTINCT FROM MAX(t.raw_text ->> 'zhCN')
               OR MIN(t.html_text ->> 'zhCN') IS DISTINCT FROM MAX(t.html_text ->> 'zhCN')
               OR MIN(t.plain_text ->> 'zhCN') IS DISTINCT FROM MAX(t.plain_text ->> 'zhCN')
               OR MIN(t.export_text ->> 'zhCN') IS DISTINCT FROM MAX(t.export_text ->> 'zhCN')
               OR MIN(t.text_builder_type) IS DISTINCT FROM MAX(t.text_builder_type)""",
        params,
    )
    modified.update(r[0] for r in cur.fetchall())

    # asset 变化 — 动态列，整行 JSONB 比较（jsonb 无 MIN/MAX，转 text 比较）。
    # 粗筛比全 14 locale（to_jsonb 序列化整行），精算层比 zhCN；粗筛宽松、精算精确。
    cur.execute(
        """SELECT a.m_id FROM card_asset_data a
           WHERE a.version_id IN (%(from)s, %(to)s) AND a.m_id = ANY(%(both)s)
           GROUP BY a.m_id
           HAVING COUNT(*) = 2
              AND MIN((to_jsonb(a) - 'version_id' - 'm_id')::text)
                  IS DISTINCT FROM MAX((to_jsonb(a) - 'version_id' - 'm_id')::text)""",
        params,
    )
    modified.update(r[0] for r in cur.fetchall())

    return modified


def enumerate_changes(cur, from_id: int, to_id: int, view_conditions) -> dict[str, Any]:
    """枚举卡牌四桶，返回 added / removed / modified / unchanged / p_from / p_to。

    unchanged = 两边都可见 ∧ 枚举层四表均无变化（both \\ modified）。
    """
    p_from = _physical_ids(cur, from_id)
    p_to = _physical_ids(cur, to_id)

    s_from = _visible_ids(cur, view_conditions, from_id)
    s_to = _visible_ids(cur, view_conditions, to_id)
    if s_from is None:
        s_from = p_from
    if s_to is None:
        s_to = p_to

    added = s_to - s_from
    removed = s_from - s_to
    both = s_from & s_to

    modified = _modified_ids(cur, both, from_id, to_id)
    unchanged = both - modified

    return {
        "added": sorted(added),
        "removed": sorted(removed),
        "modified": sorted(modified),
        "unchanged": sorted(unchanged),
        "p_from": p_from,
        "p_to": p_to,
    }


def get_changes(from_id: int, to_id: int, view_id: str, view_conditions) -> dict[str, Any]:
    """带缓存的枚举入口。同一 (from, to, view) 只算一次。"""
    key = (from_id, to_id, view_id)
    cached = _cache.get(key)
    if cached is not None:
        return cached

    conn = connect()
    try:
        cur = conn.cursor()
        result = enumerate_changes(cur, from_id, to_id, view_conditions)
    finally:
        conn.close()

    _cache[key] = result
    return result
