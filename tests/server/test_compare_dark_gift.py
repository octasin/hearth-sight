"""compare dark_gift 动态回合列单测 — 三态渲染 + 轴并集。

三态语义（2026-08-25 用户配色裁决）：灰 = 退出圈（变短）、黄 = 保持、
绿 = 新入圈（变长）；物理单侧自动推广（from-only 整圈灰、to-only 整圈绿）。
∞ 列同规则（上限摘除/保留/新增）。
"""

from src.server.api.compare.api import (
    _build_compare_row,
    _diff_turn_cell,
    _merge_turn_columns,
)


def _meta(mn, mx):
    return {"min": mn, "max": mx}


def test_shrink_lost_keep():
    # 圈 3..10 → 3..8：3..8 保持黄，9..10 退出灰
    fr, to = {"turn_range": _meta(3, 10)}, {"turn_range": _meta(3, 8)}
    assert "keep" in _diff_turn_cell(fr, to, "turn_3")
    assert "keep" in _diff_turn_cell(fr, to, "turn_8")
    assert "lost" in _diff_turn_cell(fr, to, "turn_9")
    assert "lost" in _diff_turn_cell(fr, to, "turn_10")


def test_grow_gain_keep():
    # 圈 5..10 → 3..12：3,4 新入绿，5..10 保持，11,12 新入
    fr, to = {"turn_range": _meta(5, 10)}, {"turn_range": _meta(3, 12)}
    assert "gain" in _diff_turn_cell(fr, to, "turn_3")
    assert "gain" in _diff_turn_cell(fr, to, "turn_4")
    assert "keep" in _diff_turn_cell(fr, to, "turn_5")
    assert "keep" in _diff_turn_cell(fr, to, "turn_10")
    assert "gain" in _diff_turn_cell(fr, to, "turn_11")


def test_out_of_both_is_off():
    fr, to = {"turn_range": _meta(3, 10)}, {"turn_range": _meta(5, 12)}
    assert 'class="turn-dot-c"' in _diff_turn_cell(fr, to, "turn_2")
    assert 'class="turn-dot-c"' in _diff_turn_cell(fr, to, "turn_100")


def test_single_side_from_all_lost_to_all_gain():
    fr = {"turn_range": _meta(3, 10)}
    assert "lost" in _diff_turn_cell(fr, None, "turn_5")
    assert "lost" in _diff_turn_cell(fr, None, "turn_10")
    to = {"turn_range": _meta(3, 10)}
    assert "gain" in _diff_turn_cell(None, to, "turn_5")


def test_inf_three_states():
    fr_finite, to_inf = {"turn_range": _meta(3, 10)}, {"turn_range": _meta(3, None)}
    assert "gain" in _diff_turn_cell(fr_finite, to_inf, "inf")  # 上限被摘除
    assert "keep" in _diff_turn_cell(to_inf, {"turn_range": _meta(3, None)}, "inf")
    assert "lost" in _diff_turn_cell(to_inf, fr_finite, "inf")  # 上限新增
    assert _diff_turn_cell(fr_finite, fr_finite, "inf") == ""  # 两侧都有上限 → 空


def test_min_none_means_from_zero():
    # 4853 缺失（如 #132279 双缺）= 无下限 → 从轴首回合就在圈
    fr, to = {"turn_range": _meta(None, None)}, {"turn_range": _meta(None, None)}
    assert "keep" in _diff_turn_cell(fr, to, "turn_3")
    assert "keep" in _diff_turn_cell(fr, to, "inf")


def test_merge_turn_columns_union_and_order():
    from_extra = [{"key": f"turn_{t}"} for t in (3, 4, 5)] + [{"key": "inf"}]
    to_extra = [{"key": f"turn_{t}"} for t in (5, 6, 7)] + [{"key": "inf"}]
    merged = _merge_turn_columns(from_extra, to_extra)
    assert [c["key"] for c in merged] == ["turn_3", "turn_4", "turn_5", "turn_6", "turn_7", "inf"]
    assert all(c["kind"] == "turn" and c["split"] is False for c in merged)


def test_merge_turn_columns_ignores_non_turn_extras():
    assert _merge_turn_columns([{"key": "描述"}], []) == []


def test_build_compare_row_turn_dispatch():
    columns = [{"key": "dbf_id"}, {"key": "turn_5", "kind": "turn", "html": True}]
    out = _build_compare_row(
        columns, 1, {"turn_range": _meta(3, 10)}, {"turn_range": _meta(3, 8)}
    )
    assert "turn-dot-c" in out["turn_5"]
