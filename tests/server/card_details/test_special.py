"""SpecialFields 特殊字段解析器——special.py 首套测试（战役空洞补齐）。

意图源: docs/specs/schema/config/special_fields/spec.md + specials.md（字段
声明与解析规则）、docs/specs/web/card_details/spec.md §三层字段体系（特殊
字段 = TOML 声明 label/type + 逻辑在 special.py 各自实现）。legacy 无此文件
——identity 测试用 StubSpecial 绕开，解析器零覆盖。协作者（tag_enum /
keyword_text / card_race / special_field_registry）注入受控数据，解析逻辑
与 SpecialFields 分发/缓存走真实现；访问须在 patch 生效期间（解析是惰性的，
__getitem__ 才触发）。
"""

import contextlib
from types import SimpleNamespace
from unittest.mock import patch

from src.server.api.card_details.record import special as special_module
from src.server.api.card_details.record.special import SpecialFields
from src.server.infra.game_tag import GameTag

_MODULE = "src.server.api.card_details.record.special"

# 注入的 special_fields.toml fields 声明
_FIELDS = {
    "classes": {"label": "职业", "type": "enum"},
    "race": {"label": "种族", "type": "enum"},
    "keywords": {"label": "关键字", "type": "list"},
    "ref_keywords": {"label": "引用关键字", "type": "list"},
    "set": {"label": "扩展包", "type": "str"},
    "standard": {"label": "标准", "type": "bool"},
    "wild": {"label": "狂野", "type": "bool"},
}


class StubCard:
    """CardRecord 替身——解析器消费的四个能力。"""

    def __init__(self, tags=None, ref_tags=None, set_info=None):
        self._tags = dict(tags or {})
        self._ref = dict(ref_tags or {})
        self.set_info = set_info

    def get_tag(self, tid):
        return self._tags.get(tid, 0)

    def has_tag(self, tid):
        return self.get_tag(tid) > 0

    def has_ref_tag(self, tid):
        return self._ref.get(tid, 0) > 0


def _tag_enum(labels=None, bitfield=None):
    fake = SimpleNamespace()
    fake.get_label = lambda variant, value: (labels or {}).get(value)
    fake.parse_bitfield = lambda variant, value: (bitfield or {}).get(value)
    fake.labels = lambda variant: labels or {}
    return fake


def _keyword_text(ids_names):
    fake = SimpleNamespace()
    fake.ids = lambda: list(ids_names)
    fake.get_name = lambda tid: ids_names.get(tid, "")
    return fake


def _card_race(entries):
    """entries: [(race_id, tag_id, sort_order)]。"""
    fake = SimpleNamespace()
    fake.entries = lambda: entries
    fake.tag_to_race = lambda tag_id: next(
        (r for r, t, _ in entries if t == tag_id), None)
    return fake


@contextlib.contextmanager
def _special(card, *, tag_enum=None, keyword_text=None, card_race=None):
    envs = [
        patch(f"{_MODULE}.special_field_registry",
              SimpleNamespace(data={"fields": _FIELDS})),
        patch(f"{_MODULE}.tag_enum", tag_enum or _tag_enum()),
        patch(f"{_MODULE}.keyword_text", keyword_text or _keyword_text({})),
        patch("src.server.infra.card_race.card_race", card_race or _card_race([])),
    ]
    for e in envs:
        e.start()
    try:
        yield SpecialFields(card)
    finally:
        for e in envs:
            e.stop()


# ── SpecialFields 分发与缓存 ───────────────────────────────────────────────


def test_dispatch_wraps_handler_result():
    """__getitem__ 返回 {label, type, value}——label/type 来自 TOML 声明。"""
    card = StubCard(tags={GameTag.CLASS: 4})
    with _special(card, tag_enum=_tag_enum(labels={4: "法师"})) as special:
        assert special["classes"] == {"label": "职业", "type": "enum", "value": ["法师"]}


def test_dispatch_unknown_key_returns_none():
    """未声明字段 → None（identity 规则的 None 分支依赖此语义）。"""
    with _special(StubCard()) as special:
        assert special["nonexistent"] is None


def test_getitem_caches_per_instance():
    """同一实例同 key 二次访问不重解析（设计原则：缓存结果）。"""
    calls = []

    def counting_classes(card):
        calls.append(1)
        return []

    card = StubCard()
    with patch.dict(special_module._registry, {"classes": counting_classes}), \
         _special(card) as special:
        special.__getitem__("classes")
        special.__getitem__("classes")
        special.get("classes")
    assert len(calls) == 1


# ── classes（职业）───────────────────────────────────────────────────────


def test_classes_multi_class_bitfield():
    """MULTI_CLASS > 0 → bitmask 拆解为多职业。"""
    card = StubCard(tags={GameTag.MULTI_CLASS: 0b11})
    bit = {0b11: [{"label": "法师"}, {"label": "牧师"}]}
    with _special(card, tag_enum=_tag_enum(bitfield=bit)) as special:
        assert special["classes"]["value"] == ["法师", "牧师"]


def test_classes_single_class_fallback():
    """无 MULTI（或拆解失败）→ 单职业 tag 199。"""
    card = StubCard(tags={GameTag.CLASS: 4})
    with _special(card, tag_enum=_tag_enum(labels={4: "法师"})) as special:
        assert special["classes"]["value"] == ["法师"]

    # MULTI_CLASS 有值但 parse_bitfield 返回 None → 回退 CLASS
    card2 = StubCard(tags={GameTag.MULTI_CLASS: 8, GameTag.CLASS: 4})
    with _special(card2, tag_enum=_tag_enum(labels={4: "法师"})) as special2:
        assert special2["classes"]["value"] == ["法师"]


def test_classes_none_when_empty():
    with _special(StubCard()) as special:
        assert special["classes"]["value"] == []


# ── race（种族：主种族 + 辅助 tag，按 sort_order 排序）──────────────────


def test_race_main_and_auxiliary_sorted():
    """主种族 tag 200 + 辅助种族 tag 合并，按 card_race sort_order 输出。"""
    entries = [
        (24, 2524, 3),   # 龙的辅助 tag
        (20, 2520, 1),   # 野兽
        (23, 2523, 2),   # 机械
    ]
    card = StubCard(tags={GameTag.RACE: 24, 2523: 1})  # 主=龙 + 辅助=机械
    labels = {20: {"zhCN": "野兽"}, 23: {"zhCN": "机械"}, 24: {"zhCN": "龙"}}
    with _special(card, tag_enum=_tag_enum(labels=labels),
                  card_race=_card_race(entries)) as special:
        assert special["race"]["value"] == ["机械", "龙"]  # sort_order 2 < 3


def test_race_sort_order_negative_falls_last():
    entries = [(20, 2520, -1), (24, 2524, 5)]
    card = StubCard(tags={2520: 1, 2524: 1})  # 辅助 tag 打开 → 野兽/龙
    labels = {20: {"zhCN": "野兽"}, 24: {"zhCN": "龙"}}
    with _special(card, tag_enum=_tag_enum(labels=labels),
                  card_race=_card_race(entries)) as special:
        assert special["race"]["value"] == ["龙", "野兽"]  # -1 → 999 兜底排最后


def test_race_none_when_empty():
    with _special(StubCard()) as special:
        assert special["race"]["value"] == []


# ── keywords / ref_keywords ──────────────────────────────────────────────


def test_keywords_has_and_ref_separation():
    """具有（has_tag）与引用（has_ref_tag）分道；无名关键字跳过。"""
    kw = {11: "战吼", 12: "", 13: "嘲讽"}
    card = StubCard(tags={11: 1, 12: 1}, ref_tags={13: 1})
    with _special(card, keyword_text=_keyword_text(kw)) as special:
        assert special["keywords"]["value"] == ["战吼"]      # 12 无名跳过
        assert special["ref_keywords"]["value"] == ["嘲讽"]


# ── set / standard / wild（从 set_info 派生）─────────────────────────────


def test_set_derived_fields():
    card = StubCard(set_info={"name": {"zhCN": "经典"}, "is_standard": True,
                              "is_wild": False})
    with _special(card) as special:
        assert special["set"]["value"] == ["经典"]
        assert special["standard"]["value"] is True
        assert special["wild"]["value"] is False


def test_set_derived_fields_no_set_info():
    with _special(StubCard(set_info=None)) as special:
        assert special["set"]["value"] == []
        assert special["standard"]["value"] is False
        assert special["wild"]["value"] is False
