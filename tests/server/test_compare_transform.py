"""compare transform=text_diff 列（描述）合成单测 — v2 折叠约定。

形态覆盖对齐 lab 2026-08-25-compare-transform-desc 的真库形态盘点：
同变/金卡没变/金卡=普卡/单侧（to、from）/金卡单变。
"""

from src.server.api.compare.api import (
    _build_compare_columns,
    _build_compare_row,
    _diff_transform_cell,
)

COL = {
    "key": "描述",
    "transform": "text_diff",
    "diff_sources": ["卡牌描述", "金卡描述"],
    "html": True,
}


def _row(normal: str, golden: str) -> dict:
    return {"卡牌描述": normal, "金卡描述": golden}


def test_both_changed_shows_golden_block_with_diffs():
    cell = _diff_transform_cell(
        _row("造成2点伤害", "造成4点伤害"), _row("造成3点伤害", "造成6点伤害"), COL
    )
    assert "desc-golden" in cell
    # 普卡段与金卡段都是版本 diff
    assert cell.count("diff-old") >= 2 and cell.count("diff-new") >= 2


def test_golden_unchanged_folds_even_if_differs_from_normal():
    """金卡≠普卡但版本间没变 → 折叠金卡段（v1 两侧并集 / v2 仅版本故事的分歧点）。"""
    cell = _diff_transform_cell(
        _row("获得+2/+2。", "获得+4/+4。"), _row("获得+2/+2。", "获得+4/+4。"), COL
    )
    assert "desc-golden" not in cell
    assert "获得+2/+2" in cell  # 普卡段照常


def test_golden_equals_normal_unchanged_folds():
    """金卡=普卡且两边没变 → 折叠。（金卡跟随普卡一起变时不折叠——金卡自有版本故事。）"""
    cell = _diff_transform_cell(
        _row("战吼。", "战吼。"), _row("战吼。", "战吼。"), COL
    )
    assert "desc-golden" not in cell


def test_golden_tracks_changed_normal_still_shows_block():
    """金卡每侧=普卡但普卡变了 → 金卡块在场（金卡描述同样版本间变化）。"""
    cell = _diff_transform_cell(
        _row("战吼。", "战吼。"), _row("战吼！", "战吼！"), COL
    )
    assert "desc-golden" in cell


def test_single_side_to_golden_differs():
    cell = _diff_transform_cell(None, _row("获得+2/+2。", "获得+4/+4。"), COL)
    assert "desc-golden" in cell
    assert "获得+4/+4" in cell


def test_single_side_to_golden_same_folds():
    cell = _diff_transform_cell(None, _row("战吼。", "战吼。"), COL)
    assert "desc-golden" not in cell


def test_single_side_from_golden_differs():
    cell = _diff_transform_cell(_row("获得+2/+2。", "获得+4/+4。"), None, COL)
    assert "desc-golden" in cell
    assert "获得+2/+2" in cell


def test_golden_only_change_shows_block():
    """金卡单变（普卡没变）：金卡块在场且带版本 diff，普卡段无 diff chip。"""
    cell = _diff_transform_cell(
        _row("获得+2/+2。", "获得+4/+4。"), _row("获得+2/+2。", "获得+5/+5。"), COL
    )
    assert "desc-golden" in cell
    assert "diff-old" in cell and "diff-new" in cell


def test_build_compare_row_transform_is_single_string():
    """transform 列不拆 from/to（旧行为是 html→chip split 的两个空列）。"""
    columns = [{"key": "dbf_id"}, dict(COL)]
    out = _build_compare_row(columns, 1, _row("a", "b"), _row("c", "d"))
    assert isinstance(out["描述"], str) and out["描述"]


def test_build_compare_columns_bg_minions_wiring():
    """真配置接线：bg_minions「描述」列带 transform → text 单列不拆；数字列带 nowrap。"""
    cols = _build_compare_columns("bg_minions")
    desc = next(c for c in cols if c["key"] == "描述")
    assert desc["transform"] == "text_diff"
    assert desc["kind"] == "text"
    assert desc["split"] is False
    star = next(c for c in cols if c["key"] == "星级")
    assert star.get("nowrap") is True
