"""search API 辅助层——输入归一、分页钳制、TOML 条件解包。

意图源: docs/specs/web/search/spec.md §API 协议（enabled: false 也发送参与
验证）+ search.py 模块常量注释（分页防护）+ compare/api.py 对
_unwrap_view_conditions 的消费（视图条件 TOML 展平 → parser 嵌套）。

死代码登记：_classify/_lookup_field/_process_groups 仅彼此引用，生产端点
（search_parse/cards_search/compare）全走 parser.parse()——测试不为无调用者
的代码上防线；_process_groups 自带 KeyError bug（scope 递归读顶层 rejected，
实际在 diagnostics 内），删除与否攒批裁决（台账 spec-hop 区）。
_find_colon/_split_inner 的实现物理在 search/parser.py，归 tests/search/ 批次。
"""

from src.server.api.search import (
    _clamp_pagination,
    _normalize_input,
    _unwrap_toml_condition,
    _unwrap_view_conditions,
)


# ── _normalize_input ────────────────────────────────────────────────────


def test_normalize_string_matrix_all_enabled():
    texts, enabled = _normalize_input([["火球"], ["费用:>5", "稀有度:传说"]])
    assert texts == [["火球"], ["费用:>5", "稀有度:传说"]]
    assert enabled == [[True], [True, True]]


def test_normalize_dict_format():
    """spec：chip 带 enabled 状态（灰掉也发送，参与验证不参与查询）。"""
    texts, enabled = _normalize_input(
        [[{"text": "火球", "enabled": True}, {"text": "费用:>5", "enabled": False}]])
    assert texts == [["火球", "费用:>5"]]
    assert enabled == [[True, False]]


def test_normalize_dict_defaults_and_mixed():
    texts, enabled = _normalize_input([[{"text": "火球"}]])
    assert enabled == [[True]]
    texts, enabled = _normalize_input([["火球", {"text": "费用:>5", "enabled": False}]])
    assert texts == [["火球", "费用:>5"]]
    assert enabled == [[True, False]]


def test_normalize_empty():
    assert _normalize_input([]) == ([], [])


# ── _clamp_pagination（search + compare 两端点共用）─────────────────────


def test_clamp_pagination_defaults():
    diagnostics: dict = {}
    assert _clamp_pagination({}, diagnostics) == (50, 0)
    assert diagnostics == {}


def test_clamp_pagination_in_range():
    diagnostics: dict = {}
    assert _clamp_pagination({"limit": 200, "offset": 10_000}, diagnostics) == (200, 10_000)
    assert diagnostics == {}


def test_clamp_pagination_over_limits():
    """超出上限截断并写 warnings（分页防护：_MAX_LIMIT=200/_MAX_OFFSET=10000）。"""
    diagnostics: dict = {}
    limit, offset = _clamp_pagination({"limit": 500, "offset": 99_999}, diagnostics)
    assert (limit, offset) == (200, 10_000)
    assert diagnostics["warnings"] == [
        {"reason": "limit 500 超出上限，已截断为 200"},
        {"reason": "offset 99999 超出上限，已截断为 10000"},
    ]


# ── _unwrap_toml_condition / _unwrap_view_conditions（compare 消费）────


def test_unwrap_boolean_condition_passthrough():
    """无 atom 字段的 boolean 条件原样返回。"""
    cond = {"all": [{"labels": ["鱼人"]}], "negated": False}
    assert _unwrap_toml_condition(dict(cond)) == cond


def test_unwrap_atom_labels_flattened():
    cond = {"labels": ["鱼人"], "field": "race"}
    assert _unwrap_toml_condition(cond) == {
        "field": "race", "values": (({"labels": ["鱼人"]},),),
    }


def test_unwrap_number_atom_pulls_value():
    """NumberAtom：op 连带 value/low/high 抽进 atom；negated 也归 atom。"""
    cond = {"op": ">=", "value": 5, "negated": True, "field": "cost"}
    assert _unwrap_toml_condition(cond) == {
        "field": "cost",
        "values": (({"op": ">=", "value": 5, "negated": True},),),
    }


def test_unwrap_number_atom_low_high():
    result = _unwrap_toml_condition({"op": "between", "low": 1, "high": 3})
    assert result["values"] == (({"op": "between", "low": 1, "high": 3},),)


def test_unwrap_in_op_wraps_list():
    """TOML 给单 value，parser 的 in op 要 values 列表。"""
    result = _unwrap_toml_condition({"op": "in", "value": 3})
    assert result["values"] == (({"op": "in", "values": [3]},),)


def test_unwrap_view_conditions_batch():
    result = _unwrap_view_conditions([[{"labels": ["鱼人"]}], [{"op": ">", "value": 1}]])
    assert result[0][0]["values"] == (({"labels": ["鱼人"]},),)
    assert result[1][0]["values"] == (({"op": ">", "value": 1},),)
