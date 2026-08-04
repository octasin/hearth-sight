"""表格视图搜索 — 从 cards/search API 拆出。"""

import tomllib

from src.server.api.text_diff import diff_html_text
from src.server.search.sql_builder import build_where, build_order_by, Params
from src.infra.pg import connect
from src.infra.paths import paths

# 搜索分页防护
_MAX_LIMIT = 200
_MAX_OFFSET = 10_000
_SEARCH_TIMEOUT_MS = 5_000


def _clamp_pagination(body: dict, diagnostics: dict) -> tuple[int, int]:
    """校验并钳制分页参数，超出范围写 warnings。"""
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


def _set_statement_timeout(conn):
    """为搜索连接设置语句超时。"""
    cur = conn.cursor()
    try:
        cur.execute(f"SET LOCAL statement_timeout = {_SEARCH_TIMEOUT_MS}")
    finally:
        cur.close()


def _load_table_view_config(config_name: str) -> list[dict]:
    """加载 table_views/{config_name}.toml，返回列配置列表。"""
    path = paths.root() / "config" / "table_views" / f"{config_name}.toml"
    with open(path, "rb") as f:
        data = tomllib.load(f)
    columns: list[dict] = []
    for key, cfg in data.get("columns", {}).items():
        entry = {"key": key}
        entry.update(cfg)
        columns.append(entry)
    return columns


def execute_table_search(
    query_conditions: list[list[dict]],
    version_id: int,
    order_fields,
    view: dict | None,
    view_id: str,
    body: dict,
    diagnostics: dict,
) -> dict | None:
    """执行表格视图搜索分支。非表格请求返回 None，由调用方继续瀑布流路径。"""

    table_view_name = view.get("table_view", None) if view else None
    if not table_view_name or body.get("format") == "grid":
        return None

    where, joins, params = build_where(query_conditions, version_id)
    join_sql = "\n".join(joins)

    limit, offset = _clamp_pagination(body, diagnostics)
    params["limit"] = limit
    params["offset"] = offset

    order_clause, order_joins = build_order_by(order_fields, version_id, Params())
    all_joins_sql = join_sql
    if order_joins:
        all_joins_sql += "\n" + "\n".join(order_joins)

    id_sql = f"""
        SELECT cr.m_id
        FROM card_asset_data cr
        {all_joins_sql}
        WHERE {where}
        ORDER BY {order_clause}
        LIMIT %(limit)s OFFSET %(offset)s
    """

    conn = connect()
    try:
        _set_statement_timeout(conn)
        cur = conn.cursor()
        cur.execute(id_sql, params)
        dbf_ids = [r[0] for r in cur.fetchall()]

        count_sql = f"""
            SELECT COUNT(*)
            FROM card_asset_data cr
            {join_sql}
            WHERE {where}
        """
        count_params = {k: v for k, v in params.items()
                        if k not in ("limit", "offset")}
        cur.execute(count_sql, count_params)
        total = cur.fetchone()[0]
    finally:
        conn.close()

    # 查表格数据：优先 Python builder，fallback PG function
    rows: list[dict] = []
    extra_columns: list[dict] = []
    if dbf_ids:
        from src.server.table_views import build as build_table_view

        conn = connect()
        try:
            _set_statement_timeout(conn)
            cur = conn.cursor()
            result = build_table_view(table_view_name, cur, dbf_ids, version_id)
            if result is not None:
                if isinstance(result, tuple):
                    rows, extra_columns = result
                else:
                    rows, extra_columns = result, []
            else:
                # fallback: 调用 PG table function
                table_sql = f"SELECT * FROM {table_view_name}(%(v_id)s, %(ids)s)"
                cur.execute(table_sql, {"v_id": version_id, "ids": dbf_ids})
                columns = [desc[0] for desc in cur.description]
                fetched = [dict(zip(columns, row)) for row in cur.fetchall()]
                id_order = {dbf_id: i for i, dbf_id in enumerate(dbf_ids)}
                fetched.sort(key=lambda r: id_order.get(r.get("dbf_id"), 999999))
                rows = fetched
        finally:
            conn.close()

    # ── 列变换 ──
    columns_config = _load_table_view_config(view.get("table_config", view_id))
    if extra_columns:
        columns_config = columns_config + extra_columns
    for col in columns_config:
        transform = col.get("transform")
        if transform == "text_diff":
            sources = col.get("diff_sources", [])
            if len(sources) == 2:
                normal_key, golden_key = sources
                for row in rows:
                    row[col["key"]] = diff_html_text(
                        row.get(normal_key), row.get(golden_key)
                    )
                    row.pop(normal_key, None)
                    row.pop(golden_key, None)

    return {
        "table": {
            "columns": columns_config,
            "rows": rows,
        },
        "total": total,
        "diagnostics": diagnostics,
    }
