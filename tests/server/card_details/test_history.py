"""版本历史 diff——纯函数比较 + build_history mock cursor 集成。

意图源: docs/specs/web/card_details/spec.md §GET /api/cards/{dbf_id}/history
（处理流程五步、响应结构、locale 复合类型 Python 侧提取 zhCN）与 §纯函数 vs
集成测试对照表。legacy 集成测试对 resolve_tag_label_joined 未隔离——真
tag_registry TOML 中 tag 48 恰为 scalar 才没打 PG，属碰巧绿；本版协作者全部注入。
"""

from collections import namedtuple
from types import SimpleNamespace
from unittest.mock import patch

from src.server.api.card_details.history import (
    _diff_tags,
    _diff_asset,
    _diff_text,
    _diff_set,
    _enrich_text_diffs,
    _enrich_asset_diffs,
    build_history,
)

# 注入的 tag_registry 元数据（与真 TOML 同形，值受控）
_TAG_META = {
    "48": {"game_tag_name": "COST", "name": "费用", "type": "scalar"},
    "202": {"game_tag_name": "CARDTYPE", "name": "类型", "type": "enum",
            "enum_ref": "s_cardTypeNames"},
}

# 注入的 card_asset_registry（enrich 用）
_ASSET_REGISTRY = {"fields": {
    "m_name": {"type": "locale_string"},
    "m_cost": {"type": "number"},
    "m_noteminiguid": {"type": "string"},
}}

_LocaleText = namedtuple("LocaleText", ["zhCN", "enUS"])  # 模拟 PG composite


def _null_label(tid, val):
    return None


def _mk_set_registry():
    sr = SimpleNamespace()
    sr.name = lambda sid, loc=None: {3: "经典", 5: "纳克萨玛斯"}.get(sid, "")
    return sr


# ── _diff_tags ──────────────────────────────────────────────────────────────


@patch("src.server.infra.tag_label.resolve_tag_label_joined", _null_label)
def test_tags_only_changed_included():
    """同值排除、异值/新增/移除保留（changed 全 True——历史只含有变化条目）。"""
    old = {48: 3, 202: 4}
    new = {48: 3, 202: 5, 199: 7}  # 48 同、202 变、199 增
    result = _diff_tags(old, new, _TAG_META)
    assert {r["tag_id"] for r in result} == {202, 199}
    assert all(r["changed"] is True for r in result)


@patch("src.server.infra.tag_label.resolve_tag_label_joined", _null_label)
def test_tags_removed():
    result = _diff_tags({48: 3}, {}, _TAG_META)
    assert result[0]["old_value"] == 3 and result[0]["new_value"] is None


@patch("src.server.infra.tag_label.resolve_tag_label_joined", _null_label)
def test_tags_no_changes_empty():
    assert _diff_tags({48: 3, 202: 4}, {48: 3, 202: 4}, _TAG_META) == []


@patch("src.server.infra.tag_label.resolve_tag_label_joined", _null_label)
def test_tags_metadata_and_unknown():
    result = _diff_tags({}, {48: 3}, _TAG_META)
    assert result[0]["name"] == "COST"
    assert result[0]["display_name"] == "费用"
    assert result[0]["type"] == "scalar"

    unknown = _diff_tags({}, {99999: 1}, _TAG_META)[0]
    assert unknown["name"] == "" and unknown["type"] == "unknown"


@patch("src.server.infra.tag_label.resolve_tag_label_joined",
       lambda tid, val: "随从" if val == 4 else None)
def test_tags_enum_label_resolved():
    result = _diff_tags({}, {202: 4}, _TAG_META)
    assert result[0]["new_label"] == "随从"
    assert result[0]["old_label"] is None


# ── _diff_asset ─────────────────────────────────────────────────────────────


def test_asset_changed_new_removed():
    assert _diff_asset({"m_name": "火球", "m_cost": 3}, {"m_name": "火球术", "m_cost": 3}) == [
        {"field": "m_name", "changed": True, "old_value": "火球", "new_value": "火球术"},
    ]
    assert _diff_asset({}, {"m_name": "火球"}) == [
        {"field": "m_name", "changed": True, "old_value": None, "new_value": "火球"},
    ]
    assert _diff_asset({"m_name": "火球"}, {}) == [
        {"field": "m_name", "changed": True, "old_value": "火球", "new_value": None},
    ]
    assert _diff_asset({"m_name": "火球"}, {"m_name": "火球"}) == []


# ── _diff_text ──────────────────────────────────────────────────────────────


def _full_text(raw="", btype=1):
    return {"raw_text": raw, "html_text": "", "plain_text": "", "export_text": "",
            "text_builder_type": btype}


def test_text_body_changed():
    result = _diff_text(_full_text("old", 1), _full_text("new", 1))
    assert [r["field"] for r in result] == ["raw_text"]


def test_text_builder_type_changed_with_names():
    result = _diff_text(_full_text(btype=1), _full_text(btype=3),
                        builder_type_names={1: "CardTextBuilder", 3: "QuestTextBuilder"})
    assert result == [{
        "field": "text_builder_type", "changed": True,
        "old_value": 1, "new_value": 3,
        "old_label": "CardTextBuilder", "new_label": "QuestTextBuilder",
    }]


def test_text_none_sides():
    assert _diff_text(None, None) == []
    added = _diff_text(None, _full_text("new", 1))
    assert {r["field"] for r in added} == {"raw_text", "text_builder_type"}
    removed = _diff_text(_full_text("old", 1), None)
    assert {r["field"] for r in removed} == {"raw_text", "text_builder_type"}


def test_text_no_changes():
    assert _diff_text(_full_text("t", 1), _full_text("t", 1)) == []


# ── _diff_set ───────────────────────────────────────────────────────────────


def test_diff_set_all_branches():
    sr = _mk_set_registry()
    changed = _diff_set(3, 5, sr)
    assert changed == {"changed": True, "old_set_id": 3, "new_set_id": 5,
                       "old_name": "经典", "new_name": "纳克萨玛斯"}
    same = _diff_set(3, 3, sr)
    assert same["changed"] is False
    both_none = _diff_set(None, None, sr)
    assert both_none["changed"] is False
    assert both_none["old_name"] is None and both_none["new_name"] is None


# ── _enrich_text_diffs / _enrich_asset_diffs ────────────────────────────────


def test_enrich_text_diffs():
    entries = [
        {"field": "raw_text", "changed": True, "old_value": "造成3点伤害",
         "new_value": "造成5点伤害"},
        {"field": "text_builder_type", "changed": True, "old_value": 1, "new_value": 3},
    ]
    _enrich_text_diffs(entries)
    assert "diff-old" in entries[0]["diff_html"]
    assert "diff-new" in entries[0]["diff_html"]
    assert "diff_html" not in entries[1]  # builder_type 非 body 字段


def test_enrich_text_diffs_empty_old():
    entries = [{"field": "html_text", "changed": True,
                "old_value": None, "new_value": "<b>战吼</b>"}]
    _enrich_text_diffs(entries)
    assert "diff-new" in entries[0]["diff_html"]


def test_enrich_text_diffs_identical_passthrough():
    """old==new 时 diff_version_text 原样返回 new。"""
    entries = [{"field": "plain_text", "changed": True,
                "old_value": "相同", "new_value": "相同"}]
    _enrich_text_diffs(entries)
    assert entries[0]["diff_html"] == "相同"


def test_enrich_asset_diffs_type_gates():
    """string/locale_string 注入 diff_html；number/未知字段/m_noteminiguid 跳过。"""
    entries = [
        {"field": "m_name", "changed": True, "old_value": "火球", "new_value": "冰箭"},
        {"field": "m_cost", "changed": True, "old_value": 3, "new_value": 5},
        {"field": "some_unknown", "changed": True, "old_value": "a", "new_value": "b"},
        {"field": "m_noteminiguid", "changed": True, "old_value": "abc", "new_value": "def"},
    ]
    with patch("src.server.infra.card_asset_registry.card_asset_registry",
               SimpleNamespace(data=_ASSET_REGISTRY)):
        _enrich_asset_diffs(entries)
    assert "diff_html" in entries[0]
    assert "diff_html" not in entries[1]
    assert "diff_html" not in entries[2]
    assert "diff_html" not in entries[3]  # spec：guid 仅显示原始值对比


# ── build_history（mock cursor 集成）──────────────────────────────────────


class FakeCursor:
    """按序返回各 execute 的 fetchall 结果。"""

    def __init__(self, rows_by_query):
        self._results = iter(rows_by_query)
        self._last_fetchall = None
        self._description = None

    def execute(self, sql, params=None):
        item = next(self._results)
        if isinstance(item, tuple) and len(item) == 2 and isinstance(item[1], list):
            self._last_fetchall, self._description = item
        else:
            self._last_fetchall, self._description = item, None

    def fetchall(self):
        return self._last_fetchall

    @property
    def description(self):
        if self._description is None:
            raise NotImplementedError("unexpected .description access")
        return self._description


def _history_env():
    return [
        patch("src.server.infra.tag_label.resolve_tag_label_joined", _null_label),
        patch("src.server.infra.tag_registry.tag_registry",
              SimpleNamespace(data={"tags": _TAG_META})),
        patch("src.server.infra.set_registry.set_registry", _mk_set_registry()),
        patch("src.infra.builder_type_registry.get_builder_type_names",
              lambda: {1: "标准", 3: "任务"}),
        patch("src.server.infra.card_asset_registry.card_asset_registry",
              SimpleNamespace(data=_ASSET_REGISTRY)),
    ]


def _build(rows_by_query, dbf_id=123):
    cur = FakeCursor(rows_by_query)
    conn = SimpleNamespace(cursor=lambda: cur)
    envs = _history_env()
    for e in envs:
        e.start()
    try:
        return build_history(dbf_id, conn)
    finally:
        for e in envs:
            e.stop()


# asset 查询 SELECT * 的列描述：version_id, m_id, m_name（m_name 为 composite）
_ASSET_DESC = [("version_id",), ("m_id",), ("m_name",)]


def _mk_asset(rows):
    return (rows, _ASSET_DESC)


def test_build_history_single_version_early_exit():
    result = _build([[(1, "30.0.0")]])  # versions 查询后 <2 版本即返回
    assert result == {"dbf_id": 123,
                      "versions": [{"version_id": 1, "version_name": "30.0.0"}],
                      "history": []}


def test_build_history_two_versions_no_changes():
    result = _build([
        [(1, "30.0.0"), (2, "30.2.0")],                                  # versions
        _mk_asset([(1, 123, "火球"), (2, 123, "火球")]),                  # asset
        [(1, 48, 3), (2, 48, 3)],                                        # tags
        [(1, 1, "t", "<b>t</b>", "t", "t"), (2, 1, "t", "<b>t</b>", "t", "t")],  # text
        [(1, 3), (2, 3)],                                                # set
    ])
    assert result["versions"] == [
        {"version_id": 1, "version_name": "30.0.0"},
        {"version_id": 2, "version_name": "30.2.0"},
    ]
    assert result["history"] == []  # spec：完全无变化的版本对从 history 去除


def test_build_history_tag_change():
    result = _build([
        [(1, "30.0.0"), (2, "30.2.0")],
        _mk_asset([]),
        [(1, 48, 3), (2, 48, 4)],          # tag 48: 3→4
        [(1, 1, "", "", "", ""), (2, 1, "", "", "", "")],
        [(1, 3), (2, 3)],
    ])
    entry = result["history"][0]
    assert entry["from"]["version_id"] == 1 and entry["to"]["version_id"] == 2
    assert entry["tags"] == [{
        "tag_id": 48, "name": "COST", "display_name": "费用", "type": "scalar",
        "changed": True, "old_value": 3, "new_value": 4,
        "old_label": None, "new_label": None,
    }]
    assert entry["asset"] == []
    assert entry["text"] == []
    assert entry["set"]["changed"] is False


def test_build_history_unchanged_pair_skipped():
    """v1→v2 变、v2→v3 不变 → history 只含一对。"""
    result = _build([
        [(1, "30.0.0"), (2, "30.2.0"), (3, "31.0.0")],
        _mk_asset([]),
        [(1, 48, 3), (2, 48, 4), (3, 48, 4)],
        [(1, 1, "", "", "", ""), (2, 1, "", "", "", ""), (3, 1, "", "", "", "")],
        [(1, 3), (2, 3), (3, 3)],
    ])
    assert len(result["history"]) == 1
    assert result["history"][0]["from"]["version_id"] == 1
    assert result["history"][0]["to"]["version_id"] == 2


def test_build_history_set_only_change():
    """tags/asset/text 全同、set 变更 → history 一条且仅 set 段有变化。"""
    result = _build([
        [(1, "30.0.0"), (2, "30.2.0")],
        _mk_asset([]),
        [(1, 48, 3), (2, 48, 3)],
        [(1, 1, "", "", "", ""), (2, 1, "", "", "", "")],
        [(1, 3), (2, 5)],                  # set 3→5
    ])
    assert len(result["history"]) == 1
    entry = result["history"][0]
    assert entry["tags"] == [] and entry["asset"] == [] and entry["text"] == []
    assert entry["set"] == {"changed": True, "old_set_id": 3, "new_set_id": 5,
                            "old_name": "经典", "new_name": "纳克萨玛斯"}


def test_build_history_composite_zhcn_extraction():
    """spec：locale_text 复合类型 Python 侧提取 zhCN——asset 列与 text 列两路。"""
    result = _build([
        [(1, "30.0.0"), (2, "30.2.0")],
        _mk_asset([
            (1, 123, _LocaleText("火球", "Fireball")),
            (2, 123, _LocaleText("火球术", "Fireball2")),
        ]),
        [(1, 48, 3), (2, 48, 3)],
        [(1, 1, _LocaleText("旧", "old"), "", "", ""),
         (2, 1, _LocaleText("新", "new"), "", "", "")],
        [(1, 3), (2, 3)],
    ])
    entry = result["history"][0]
    # asset：composite → zhCN 文本；version_id/m_id 剔除不进 diff
    assert entry["asset"] == [{"field": "m_name", "changed": True,
                               "old_value": "火球", "new_value": "火球术",
                               "diff_html": entry["asset"][0]["diff_html"]}]
    assert "diff-new" in entry["asset"][0]["diff_html"]  # 火球→火球术 为纯插入
    # text：composite → zhCN 文本，body 字段带 diff_html
    raw = next(t for t in entry["text"] if t["field"] == "raw_text")
    assert raw["old_value"] == "旧" and raw["new_value"] == "新"
    assert "diff-new" in raw["diff_html"]
