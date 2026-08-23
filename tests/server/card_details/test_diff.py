"""CardDiff——两版本结构化对比（tags/asset/text/set 四 section）。

意图源: docs/specs/web/card_details/spec.md §版本对比端点（含"未变化条目仍返回
但标记 changed: false"与 left=target/new、right=baseline/old 的方向约定）。
CardRecord 用 capability stub（raw_tags 用真 TagValue）；tag_registry /
card_asset_registry / set_registry / resolve_tag_label_joined 全部注入——
legacy 依赖真 config/tag_registry.toml 文案与真 card_asset_registry 键的
耦合弃（配置文案改动会误伤测试）。
"""

from types import SimpleNamespace
from unittest.mock import patch

from src.server.api.card_details.diff import CardDiff
from src.server.api.card_details.record.card import TagValue

_MODULE = "src.server.api.card_details.diff"

# 注入的 tag_registry 元数据（48=scalar、202=enum、47=bitfield）
_TAG_REGISTRY = {"tags": {
    "48": {"game_tag_name": "COST", "name": "费用", "type": "scalar"},
    "202": {"game_tag_name": "CARDTYPE", "name": "类型", "type": "enum",
            "enum_ref": "s_cardTypeNames"},
    "47": {"game_tag_name": "ATK", "name": "攻击力", "type": "bitfield",
           "bit_enum": "s_atkNames"},
}}

# 注入的 card_asset_registry（m_name=locale_string，m_id=number）
_ASSET_REGISTRY = {"fields": {
    "m_id": {"type": "number", "order": 1},
    "m_name": {"type": "locale_string", "order": 2},
}}

_SET_NAMES = {3: "经典", 2: "基本"}


def _set_registry():
    sr = SimpleNamespace()
    sr.name = lambda sid, loc=None: _SET_NAMES.get(sid, "")
    return sr


def _diff_env():
    """CardDiff 协作者注入上下文（构造期读 card_asset_registry，须包住构造）。"""
    return [
        patch(f"{_MODULE}.tag_registry", SimpleNamespace(data=_TAG_REGISTRY)),
        patch(f"{_MODULE}.card_asset_registry", SimpleNamespace(data=_ASSET_REGISTRY)),
        patch(f"{_MODULE}.set_registry", _set_registry()),
    ]


def _tv(v):
    return TagValue(origin_value=v, is_power_keyword=False, is_reference=False,
                    value=v, ref_value=None)


def _card(raw_tags=None, asset=None, card_text=None, set_id=None):
    return SimpleNamespace(
        raw_tags=raw_tags or {},
        asset=asset or {},
        card_text=card_text,
        set_id=set_id,
    )


def _make(left, right, locale="zhCN"):
    with patch(f"{_MODULE}.resolve_tag_label_joined", return_value=None):
        envs = _diff_env()
        for e in envs:
            e.start()
        try:
            return CardDiff(left, right, locale=locale)
        finally:
            for e in envs:
                e.stop()


# ── tags ──────────────────────────────────────────────────────────────────


def test_tags_added_removed_unchanged():
    """spec：union 两个版本所有 tag_id；未变化仍返回 changed=False。"""
    left = _card(raw_tags={48: _tv(5), 47: _tv(3)})   # 48 变更、47 新增
    right = _card(raw_tags={48: _tv(3), 202: _tv(4)})  # 202 移除
    tags = _make(left, right).tags
    by_id = {t["tag_id"]: t for t in tags}
    assert set(by_id) == {48, 47, 202}
    assert by_id[48]["old_value"] == 3 and by_id[48]["new_value"] == 5
    assert by_id[48]["changed"] is True
    assert by_id[47]["old_value"] is None and by_id[47]["new_value"] == 3
    assert by_id[47]["changed"] is True
    assert by_id[202]["old_value"] == 4 and by_id[202]["new_value"] is None
    assert by_id[202]["changed"] is True


def test_tags_same_value_not_changed():
    left = _card(raw_tags={48: _tv(5)})
    right = _card(raw_tags={48: _tv(5)})
    t = _make(left, right).tags[0]
    assert t["changed"] is False
    assert t["old_value"] == 5 and t["new_value"] == 5


def test_tags_metadata_from_registry():
    left = _card(raw_tags={48: _tv(5)})
    right = _card(raw_tags={})
    t = _make(left, right).tags[0]
    assert t["name"] == "COST"
    assert t["display_name"] == "费用"
    assert t["type"] == "scalar"


def test_tags_scalar_labels_none():
    left = _card(raw_tags={48: _tv(6)})
    right = _card(raw_tags={48: _tv(5)})
    t = _make(left, right).tags[0]
    assert t["old_label"] is None and t["new_label"] is None


def test_tags_enum_label_resolved():
    left = _card(raw_tags={202: _tv(4)})
    right = _card(raw_tags={})
    with patch(f"{_MODULE}.resolve_tag_label_joined",
               lambda tid, val: "随从" if val == 4 else None):
        envs = _diff_env()
        for e in envs:
            e.start()
        try:
            diff = CardDiff(left, right)
            tags = diff.tags
        finally:
            for e in envs:
                e.stop()
    assert tags[0]["new_label"] == "随从"
    assert tags[0]["old_label"] is None


def test_tags_sorted_by_id():
    left = _card(raw_tags={202: _tv(4), 48: _tv(5), 47: _tv(1)})
    tags = _make(left, _card()).tags
    assert [t["tag_id"] for t in tags] == [47, 48, 202]


# ── asset ─────────────────────────────────────────────────────────────────


def test_asset_locale_field_compared_in_locale():
    """locale 字段只比较指定 locale——zhCN 差异 + enUS 相同 → zhCN 视角 changed。"""
    left = _card(asset={"m_name": {"zhCN": "火球", "enUS": "Fireball"}})
    right = _card(asset={"m_name": {"zhCN": "火球术", "enUS": "Fireball"}})
    name = next(a for a in _make(left, right).asset if a["field"] == "m_name")
    assert name["changed"] is True
    assert name["old_value"] == "火球术" and name["new_value"] == "火球"

    # enUS 视角下无差异
    name_en = next(a for a in _make(left, right, locale="enUS").asset
                   if a["field"] == "m_name")
    assert name_en["changed"] is False


def test_asset_locale_other_locale_difference_ignored():
    """enUS 有差异、zhCN 相同 → zhCN 视角 changed=False。"""
    left = _card(asset={"m_name": {"zhCN": "火球", "enUS": "Fireball!"}})
    right = _card(asset={"m_name": {"zhCN": "火球", "enUS": "Fireball"}})
    name = next(a for a in _make(left, right).asset if a["field"] == "m_name")
    assert name["changed"] is False


def test_asset_non_locale_field():
    left = _card(asset={"m_id": 100})
    right = _card(asset={"m_id": 200})
    f = next(a for a in _make(left, right).asset if a["field"] == "m_id")
    assert f["changed"] is True
    assert f["old_value"] == 200 and f["new_value"] == 100

    same = next(a for a in _make(_card(asset={"m_id": 100}),
                                 _card(asset={"m_id": 100})).asset
                if a["field"] == "m_id")
    assert same["changed"] is False


def test_asset_missing_side_is_none():
    left = _card(asset={"m_name": {"zhCN": "火球"}})
    right = _card(asset={})
    name = next(a for a in _make(left, right).asset if a["field"] == "m_name")
    assert name["changed"] is True
    assert name["old_value"] is None and name["new_value"] == "火球"


# ── text ──────────────────────────────────────────────────────────────────


def test_text_both_none():
    assert _make(_card(card_text=None), _card(card_text=None)).text == []


def _full_text(raw=""):
    return {
        "raw_text": {"zhCN": raw}, "html_text": {"zhCN": ""},
        "export_text": {"zhCN": ""}, "plain_text": {"zhCN": ""},
        "text_builder_type": 1, "text_builder_name": "标准",
    }


def test_text_one_side_none():
    """一侧无 text → 有值 body 字段与 builder_type 变更；空 body 字段 "" == "" 不变。"""
    diff = _make(_card(card_text=None), _card(card_text=_full_text("造成6点伤害")))
    assert len(diff.text) == 5  # 4 body + text_builder_type
    by_field = {t["field"]: t["changed"] for t in diff.text}
    assert by_field == {"raw_text": True, "html_text": False,
                        "export_text": False, "plain_text": False,
                        "text_builder_type": True}


def test_text_body_field_change():
    left = _card(card_text=_full_text("造成6点伤害"))
    right = _card(card_text=_full_text("造成4点伤害"))
    raw = next(t for t in _make(left, right).text if t["field"] == "raw_text")
    assert raw["changed"] is True
    assert raw["old_value"] == "造成4点伤害" and raw["new_value"] == "造成6点伤害"
    assert raw["locale"] == "zhCN"


def test_text_builder_type_with_names():
    left = _card(card_text={**_full_text(), "text_builder_type": 2,
                            "text_builder_name": "关键词"})
    right = _card(card_text=_full_text())
    bt = next(t for t in _make(left, right).text if t["field"] == "text_builder_type")
    assert bt["changed"] is True
    assert bt["old_value"] == 1 and bt["new_value"] == 2
    assert bt["old_label"] == "标准" and bt["new_label"] == "关键词"
    assert bt["locale"] is None


def test_text_all_same():
    ct = _full_text("造成6点伤害")
    diff = _make(_card(card_text=ct), _card(card_text=dict(ct)))
    assert all(t["changed"] is False for t in diff.text)


def test_text_locale_extraction():
    left = _card(card_text=_full_text("火球"))
    right = _card(card_text=_full_text("火球"))
    left.card_text["raw_text"] = {"zhCN": "火球", "enUS": "Fireball!"}
    right.card_text["raw_text"] = {"zhCN": "火球", "enUS": "Fireball"}
    raw = next(t for t in _make(left, right, locale="enUS").text
               if t["field"] == "raw_text")
    assert raw["changed"] is True
    assert raw["old_value"] == "Fireball" and raw["new_value"] == "Fireball!"


# ── set ───────────────────────────────────────────────────────────────────


def test_set_changed_with_names():
    s = _make(_card(set_id=3), _card(set_id=2)).set
    assert s == {
        "changed": True, "old_set_id": 2, "new_set_id": 3,
        "old_name": "基本", "new_name": "经典",
    }


def test_set_unchanged_and_none():
    s = _make(_card(set_id=3), _card(set_id=3)).set
    assert s["changed"] is False
    s2 = _make(_card(set_id=None), _card(set_id=None)).set
    assert s2["changed"] is False
    assert s2["old_name"] is None and s2["new_name"] is None


def test_set_none_vs_value():
    s = _make(_card(set_id=None), _card(set_id=3)).set
    assert s["changed"] is True
    assert s["new_set_id"] is None and s["old_set_id"] == 3
    assert s["new_name"] is None


# ── has_changes ───────────────────────────────────────────────────────────


def test_has_changes_false_when_all_same():
    ct = _full_text("造成6点伤害")
    left = _card(raw_tags={48: _tv(5)}, asset={"m_name": {"zhCN": "火球"}},
                 card_text=ct, set_id=3)
    right = _card(raw_tags={48: _tv(5)}, asset={"m_name": {"zhCN": "火球"}},
                  card_text=dict(ct), set_id=3)
    assert _make(left, right).has_changes is False


def test_has_changes_each_section():
    """四 section 任一变更 → True（spec：has_changes 为四者 changed 的 OR）。"""
    cases = [
        (_card(raw_tags={48: _tv(6)}), _card(raw_tags={48: _tv(5)})),
        (_card(asset={"m_name": {"zhCN": "火球"}}), _card(asset={"m_name": {"zhCN": "火球术"}})),
        (_card(card_text=_full_text("A")), _card(card_text=_full_text("B"))),
        (_card(set_id=3), _card(set_id=2)),
    ]
    for left, right in cases:
        assert _make(left, right).has_changes is True, (left, right)
