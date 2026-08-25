"""compare 端点 — POST /api/cards/compare。

枚举（缓存）→ 排序 → 分页 → 精算（diff_page）→ grid / table 响应。
"""

from __future__ import annotations

import html
import tomllib
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from src.infra.pg import connect
from src.infra.paths import paths
from src.server.api.compare.diff_page import diff_page_cards
from src.server.api.compare.enumerate import get_changes
from src.server.api.search import _normalize_input, _unwrap_view_conditions
from src.server.api.text_diff import diff_version_text
from src.server.infra.card_views import card_views as _cv
from src.server.search.parser import parse, parse_order_by
from src.server.search.sql_builder import Params, build_order_by, build_where

router = APIRouter(prefix="/api")

_MAX_LIMIT = 200
_MAX_OFFSET = 10_000
_SEARCH_TIMEOUT_MS = 5_000

_BUCKET_ORDER = ("removed", "added", "modified", "unchanged")


def _set_statement_timeout(conn):
    cur = conn.cursor()
    try:
        cur.execute(f"SET LOCAL statement_timeout = {_SEARCH_TIMEOUT_MS}")
    finally:
        cur.close()


def _clamp_pagination(body: dict, diagnostics: dict) -> tuple[int, int]:
    limit = body.get("limit", 50)
    offset = body.get("offset", 0)
    if limit > _MAX_LIMIT:
        diagnostics.setdefault("warnings", []).append(
            {"reason": f"limit {limit} 超出上限，已截断为 {_MAX_LIMIT}"}
        )
        limit = _MAX_LIMIT
    if offset > _MAX_OFFSET:
        diagnostics.setdefault("warnings", []).append(
            {"reason": f"offset {offset} 超出上限，已截断为 {_MAX_OFFSET}"}
        )
        offset = _MAX_OFFSET
    return limit, offset


def _load_names(cur, dbf_ids: list[int], version_id: int) -> dict[int, str]:
    if not dbf_ids:
        return {}
    cur.execute(
        "SELECT m_id, m_name ->> 'zhCN' FROM card_asset_data"
        " WHERE version_id = %s AND m_id = ANY(%s)",
        (version_id, dbf_ids),
    )
    return {r[0]: r[1] or "" for r in cur.fetchall()}


def _esc_cell(value: Any) -> str:
    """HTML 转义单元格文本（未变化的单侧值）。"""
    if value is None:
        return ""
    return html.escape(str(value), quote=False)


def _diff_text_cell(from_val: Any, to_val: Any) -> str:
    """文本列单元格：变化 → 字符级 diff_html；未变化 → 单侧值转义。"""
    if from_val is None:
        return _esc_cell(to_val)
    if to_val is None:
        return _esc_cell(from_val)
    if str(from_val) != str(to_val):
        return diff_version_text(str(from_val), str(to_val))
    return _esc_cell(to_val)


def _diff_stats_cell(from_val: Any, to_val: Any) -> str:
    """stats 列单元格：变化 → 旧值 + 新值并排；未变化 → 单侧值转义。"""
    if from_val is None:
        return _esc_cell(to_val)
    if to_val is None:
        return _esc_cell(from_val)
    if from_val != to_val:
        return (
            f'<span class="stat-diff-old">{_esc_cell(from_val)}</span>'
            f'<span class="stat-diff-new">{_esc_cell(to_val)}</span>'
        )
    return _esc_cell(to_val)


def _build_compare_columns(table_config: str) -> list[dict]:
    """读 TOML 列定义，按列类型分类：chip（html 列，拆 from/to）/ stats / text。"""
    columns = _load_table_columns(table_config)
    out: list[dict] = []
    for col in columns:
        key = col["key"]
        entry = dict(col)
        if col.get("html"):
            entry["kind"] = "chip"
            entry["split"] = True
        elif key == "stats":
            entry["kind"] = "stats"
            entry["html"] = True
        else:
            entry["kind"] = "text"
            entry["html"] = True  # 后端已产出安全 HTML（diff_html 或转义后的单侧值）
        out.append(entry)
    return out


def _build_compare_row(columns: list[dict], dbf: int, from_row: dict | None, to_row: dict | None) -> dict:
    """对一张卡逐列 diff，产出行值。物理增删（一侧无行）只显示单侧值。"""
    row: dict[str, Any] = {}
    for col in columns:
        key = col["key"]
        if key == "dbf_id":
            row[key] = dbf
            continue
        kind = col["kind"]
        from_val = from_row.get(key) if from_row else None
        to_val = to_row.get(key) if to_row else None
        if kind == "chip":
            row[key] = {"from": from_val or "", "to": to_val or ""}
        elif kind == "stats":
            row[key] = _diff_stats_cell(from_val, to_val)
        else:
            row[key] = _diff_text_cell(from_val, to_val)
    return row


def _load_table_columns(config_name: str) -> list[dict]:
    path = paths.root() / "config" / "table_views" / f"{config_name}.toml"
    with open(path, "rb") as f:
        data = tomllib.load(f)
    columns: list[dict] = []
    for key, cfg in data.get("columns", {}).items():
        entry = {"key": key}
        entry.update(cfg)
        columns.append(entry)
    return columns


def _search_filter_ids(cur, or_groups, to_id: int) -> set[int] | None:
    """解析搜索条件（作用在 to 版本），返回满足条件的 m_id 集合。

    or_groups 为空 → None（不过滤）。
    """
    if not or_groups:
        return None
    texts, enabled = _normalize_input(or_groups)
    enabled_texts: list[list[str]] = []
    for gi, group in enumerate(texts):
        enabled_group = [t for ui, t in enumerate(group) if enabled[gi][ui]]
        if enabled_group:
            enabled_texts.append(enabled_group)
    if not enabled_texts:
        return None

    conditions, _ = parse(enabled_texts)
    where, joins, params = build_where(conditions, to_id)
    join_sql = "\n".join(joins)
    sql = f"SELECT cr.m_id FROM card_asset_data cr {join_sql} WHERE {where}"
    cur.execute(sql, params)
    return {r[0] for r in cur.fetchall()}


@router.post("/cards/compare")
async def cards_compare(request: Request):
    body = await request.json()
    from_id = body.get("from")
    to_id = body.get("to")
    if from_id is None or to_id is None:
        raise HTTPException(422, "from / to 必填")
    if from_id >= to_id:
        raise HTTPException(422, "from 必须小于 to")

    diagnostics: dict[str, Any] = {}

    # ── view 背景条件 ──
    view_id = body.get("view")
    view_conditions = None
    view = None
    if view_id:
        view = _cv.get(view_id)
        if view is None:
            return {
                "total": 0,
                "buckets": {"added": 0, "removed": 0, "modified": 0, "unchanged": 0},
                "cards": [],
                "diagnostics": {"rejected": 1, "warnings": [{"reason": f"未知视图: {view_id}"}]},
            }
        view_groups = view.get("groups", [])
        if view_groups:
            view_conditions = _unwrap_view_conditions([list(g["conditions"]) for g in view_groups])

    # ── 枚举（带缓存）──
    changes = get_changes(from_id, to_id, view_id or "", view_conditions)
    added: list[int] = changes["added"]
    removed: list[int] = changes["removed"]
    modified: list[int] = changes["modified"]
    unchanged: list[int] = changes["unchanged"]
    p_from: set[int] = changes["p_from"]
    p_to: set[int] = changes["p_to"]

    bucket_map: dict[int, str] = {}
    for d in added:
        bucket_map[d] = "added"
    for d in removed:
        bucket_map[d] = "removed"
    for d in modified:
        bucket_map[d] = "modified"
    for d in unchanged:
        bucket_map[d] = "unchanged"

    conn = connect()
    try:
        _set_statement_timeout(conn)
        cur = conn.cursor()

        # ── 搜索过滤（作用在 to）──
        filtered = _search_filter_ids(cur, body.get("or_groups", []), to_id)
        if filtered is not None:
            added = [d for d in added if d in filtered]
            removed = [d for d in removed if d in filtered]
            modified = [d for d in modified if d in filtered]
            unchanged = [d for d in unchanged if d in filtered]

        # ── 排序 ──
        order_raw = body.get("order_by", [])
        order_fields, order_warnings = parse_order_by(order_raw) if order_raw else ([], [])
        if order_warnings:
            diagnostics.setdefault("warnings", []).extend(
                {"reason": f"排序: {w['reason']}"} for w in order_warnings
            )

        if order_fields:
            order_clause, order_joins = build_order_by(order_fields, to_id, Params())
            join_sql = "\n".join(order_joins)
            to_side = [d for d in added + modified + removed + unchanged if d in p_to]
            phys_removed = [d for d in removed if d not in p_to]
            ordered: list[int] = []
            if to_side:
                cur.execute(
                    f"SELECT cr.m_id FROM card_asset_data cr {join_sql}"
                    " WHERE cr.version_id = %(v)s AND cr.m_id = ANY(%(ids)s)"
                    f" ORDER BY {order_clause}",
                    {"v": to_id, "ids": to_side},
                )
                ordered = [r[0] for r in cur.fetchall()]
            if phys_removed:
                cur.execute(
                    f"SELECT cr.m_id FROM card_asset_data cr {join_sql}"
                    " WHERE cr.version_id = %(v)s AND cr.m_id = ANY(%(ids)s)"
                    f" ORDER BY {order_clause}",
                    {"v": from_id, "ids": phys_removed},
                )
                ordered += [r[0] for r in cur.fetchall()]
        else:
            # 默认桶序 _BUCKET_ORDER，组内 dbf_id 升序
            bucket_lists = {
                "removed": removed,
                "added": added,
                "modified": modified,
                "unchanged": unchanged,
            }
            ordered = [d for b in _BUCKET_ORDER for d in bucket_lists[b]]

        total = len(ordered)

        # ── 分页 ──
        limit, offset = _clamp_pagination(body, diagnostics)
        page_ids = ordered[offset : offset + limit]

        # ── 精算层 ──
        # unchanged 枚举层已判四表无变化（粗筛无变化 ⇒ 精算无变化），跳过精算，
        # diff = null；前端据此渲染单侧图不并排。
        diffable = [d for d in page_ids if bucket_map.get(d) != "unchanged"]
        diff_map = diff_page_cards(cur, diffable, from_id, to_id)

        # ── name ──
        to_side_names = [d for d in page_ids if d in p_to]
        from_side_names = [d for d in page_ids if d not in p_to]
        names = _load_names(cur, to_side_names, to_id)
        names.update(_load_names(cur, from_side_names, from_id))

        format_ = body.get("format", "grid")

        if format_ == "table":
            from src.server.table_views import build as build_table_view

            table_view_name = view.get("table_view", "card_view_all_cards") if view else "card_view_all_cards"
            table_config = view.get("table_config", "all_cards") if view else "all_cards"

            columns = _build_compare_columns(table_config)

            from_side = [d for d in page_ids if d in p_from]
            to_side = [d for d in page_ids if d in p_to]
            from_rows = build_table_view(table_view_name, cur, from_side, from_id) or []
            to_rows = build_table_view(table_view_name, cur, to_side, to_id) or []
            from_by_dbf: dict[int, dict] = {r.get("dbf_id"): r for r in from_rows}
            to_by_dbf: dict[int, dict] = {r.get("dbf_id"): r for r in to_rows}

            rows = [
                _build_compare_row(columns, dbf, from_by_dbf.get(dbf), to_by_dbf.get(dbf))
                for dbf in page_ids
            ]

            return {"total": total, "table": {"columns": columns, "rows": rows}, "diagnostics": diagnostics}

        cards = [
            {
                "dbf_id": dbf,
                "bucket": bucket_map.get(dbf, "modified"),
                "name": names.get(dbf, ""),
                "diff": diff_map.get(dbf),
            }
            for dbf in page_ids
        ]

        return {
            "total": total,
            "buckets": {
                "added": len(added),
                "removed": len(removed),
                "modified": len(modified),
                "unchanged": len(unchanged),
            },
            "cards": cards,
            "diagnostics": diagnostics,
        }
    finally:
        conn.close()
