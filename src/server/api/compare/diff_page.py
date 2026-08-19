"""compare 精算层 — 当前页每张卡复用 history 纯函数做四维度 diff。

对当前页的 dbf_id 批量查 from / to 两个版本的四表数据，复用
``history.py`` 的 ``_diff_*`` + ``_enrich_*`` 生成含 diff_html 的 diff。
物理增删（一侧无 asset 数据）返回 None。
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from src.server.api.card_details.history import (
    _diff_tags,
    _diff_asset,
    _diff_text,
    _diff_set,
    _enrich_text_diffs,
    _enrich_asset_diffs,
)


def _load_version_data(cur, dbf_ids: list[int], version_id: int) -> tuple:
    """批量加载一批卡在单个版本的四表数据。

    返回 (tags, asset, text, set_map)，按 dbf_id 分组。locale_text 列提取 zhCN
    字符串，与 history 纯函数期望的输入格式一致。
    """
    if not dbf_ids:
        return {}, {}, {}, {}

    # tags: {dbf_id: {tag_id: origin_value}}
    cur.execute(
        "SELECT dbf_id, tag_id, origin_value FROM card_tag"
        " WHERE version_id = %s AND dbf_id = ANY(%s)",
        (version_id, dbf_ids),
    )
    tags: dict[int, dict[int, int]] = defaultdict(dict)
    for r in cur.fetchall():
        tags[r[0]][r[1]] = r[2]

    # asset: {dbf_id: {col: value}}，locale_text 提取 zhCN
    cur.execute(
        "SELECT * FROM card_asset_data WHERE version_id = %s AND m_id = ANY(%s)",
        (version_id, dbf_ids),
    )
    col_names = [d[0] for d in cur.description]
    m_id_idx = col_names.index("m_id")
    asset: dict[int, dict[str, Any]] = {}
    for row in cur.fetchall():
        rd: dict[str, Any] = {}
        for i, cn in enumerate(col_names):
            if cn in ("version_id", "m_id"):
                continue
            val = row[i]
            if hasattr(val, "_fields"):
                rd[cn] = getattr(val, "zhCN", "") or ""
            else:
                rd[cn] = val
        asset[row[m_id_idx]] = rd

    # text: {dbf_id: {field: zhCN_str, text_builder_type}}
    cur.execute(
        "SELECT dbf_id, text_builder_type, raw_text, html_text, plain_text, export_text"
        " FROM card_text WHERE version_id = %s AND dbf_id = ANY(%s)",
        (version_id, dbf_ids),
    )
    text: dict[int, dict[str, Any]] = {}
    for r in cur.fetchall():
        text[r[0]] = {
            "text_builder_type": r[1],
            "raw_text": r[2].zhCN if hasattr(r[2], "zhCN") else (r[2] or ""),
            "html_text": r[3].zhCN if hasattr(r[3], "zhCN") else (r[3] or ""),
            "plain_text": r[4].zhCN if hasattr(r[4], "zhCN") else (r[4] or ""),
            "export_text": r[5].zhCN if hasattr(r[5], "zhCN") else (r[5] or ""),
        }

    # set: {dbf_id: set_id}
    cur.execute(
        "SELECT dbf_id, set_id FROM card_set WHERE version_id = %s AND dbf_id = ANY(%s)",
        (version_id, dbf_ids),
    )
    set_map: dict[int, int | None] = {r[0]: r[1] for r in cur.fetchall()}

    return dict(tags), asset, text, set_map


def diff_page_cards(cur, dbf_ids: list[int], from_id: int, to_id: int) -> dict[int, dict | None]:
    """对每张卡生成 from / to 两版本四维度 diff。

    返回 {dbf_id: diff_dict | None}。物理增删（一侧无 asset）返回 None。
    """
    from src.infra.builder_type_registry import get_builder_type_names
    from src.server.infra.tag_registry import tag_registry
    from src.server.infra.set_registry import set_registry

    old_tags, old_asset, old_text, old_set = _load_version_data(cur, dbf_ids, from_id)
    new_tags, new_asset, new_text, new_set = _load_version_data(cur, dbf_ids, to_id)

    tag_meta_data = tag_registry.data.get("tags", {})
    try:
        builder_type_names = get_builder_type_names()
        if not isinstance(builder_type_names, dict):
            builder_type_names = {}
    except Exception:
        builder_type_names = {}

    result: dict[int, dict | None] = {}
    for dbf in dbf_ids:
        # 物理增删：一侧无 asset → 不 diff
        if dbf not in old_asset or dbf not in new_asset:
            result[dbf] = None
            continue

        tags = _diff_tags(old_tags.get(dbf, {}), new_tags.get(dbf, {}), tag_meta_data)
        asset = _diff_asset(old_asset[dbf], new_asset[dbf])
        text = _diff_text(old_text.get(dbf), new_text.get(dbf), builder_type_names)

        _enrich_text_diffs(text)
        _enrich_asset_diffs(asset)

        set_diff = _diff_set(old_set.get(dbf), new_set.get(dbf), set_registry)

        result[dbf] = {
            "tags": tags,
            "asset": asset,
            "text": text,
            "set": set_diff,
        }

    return result
