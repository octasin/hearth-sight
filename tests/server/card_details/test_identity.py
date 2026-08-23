"""Identity chip 规则与 build_identity。

意图源: docs/specs/web/card_details/spec.md §派生属性 identity + §identity 后端
全权控制（顺序由注册序单方面决定，前端按返回顺序渲染）。StubCard 是 identity
规则的 capability seam（规则只依赖 special/set_info/has_tag/get_tag）；label 解析
走 patch resolve_tag_label（tag_enum 依赖隔离）。
"""

from unittest.mock import patch

from src.server.api.card_details.display.identity import (
    build_identity,
    player_class,
    card_set_chip,
    card_type_chip,
    rarity_chip,
    race_chip,
    spell_school_chip,
    _chip_class,
)
from src.server.infra.game_tag import GameTag

_RESOLVE = "src.server.api.card_details.display.identity.resolve_tag_label"


# ── Stub helpers ──────────────────────────────────────────────────────────


class StubSpecial:
    """SpecialFields 替身——与真 _resolve 一致：未知 key 返回 None。"""

    def __init__(self, fields=None):
        self._fields = dict(fields or {})

    def __getitem__(self, key):
        return self._fields.get(key)


class StubCard:
    """CardRecord 替身——identity 规则消费的四个能力。"""

    def __init__(self, special_fields=None, set_info=None, tags=None):
        self.special = StubSpecial(special_fields)
        self.set_info = set_info
        self._tags = dict(tags or {})

    def has_tag(self, tag_id):
        return self.get_tag(tag_id) > 0

    def get_tag(self, tag_id):
        return self._tags.get(tag_id, 0)


# ── player_class ──────────────────────────────────────────────────────────


def test_player_class_single():
    card = StubCard(special_fields={
        "classes": {"label": "职业", "type": "enum", "value": ["法师"]},
    })
    assert player_class(card) == [{"category": "职业", "label": "法师"}]


def test_player_class_multiple():
    """多职业（bitfield 解析结果）展开为多个 chip。"""
    card = StubCard(special_fields={
        "classes": {"label": "职业", "type": "bitfield", "value": ["法师", "牧师"]},
    })
    result = player_class(card)
    assert result == [
        {"category": "职业", "label": "法师"},
        {"category": "职业", "label": "牧师"},
    ]


def test_player_class_none_and_empty():
    assert player_class(StubCard(special_fields={"classes": None})) is None
    assert player_class(StubCard(special_fields={
        "classes": {"label": "职业", "type": "enum", "value": []},
    })) is None
    assert player_class(StubCard(special_fields={})) is None


# ── card_set_chip ─────────────────────────────────────────────────────────


def test_card_set_with_name():
    card = StubCard(set_info={"name": {"zhCN": "经典", "enUS": "Classic"}})
    assert card_set_chip(card) == {"category": "系列", "label": "经典"}


def test_card_set_no_set_info():
    assert card_set_chip(StubCard(set_info=None)) is None


def test_card_set_empty_or_malformed_name():
    """无 name 或 name 非 dict（isinstance 守卫）→ None。"""
    assert card_set_chip(StubCard(set_info={"name": {}})) is None
    assert card_set_chip(StubCard(set_info={"name": "classic"})) is None


# ── card_type_chip / rarity_chip / spell_school_chip ──────────────────────


def test_card_type_chip_hit_and_miss():
    card = StubCard(tags={GameTag.CARD_TYPE: 4})  # 4 = MINION
    with patch(_RESOLVE, return_value="随从"):
        assert card_type_chip(card) == {"category": "类型", "label": "随从"}
    # tag 缺失 / label 解析失败 → None
    assert card_type_chip(StubCard(tags={})) is None
    with patch(_RESOLVE, return_value=None):
        assert card_type_chip(card) is None


def test_rarity_chip_hit_and_gates():
    card = StubCard(tags={GameTag.RARITY: 5})  # 5 = LEGENDARY
    with patch(_RESOLVE, return_value="传说"):
        assert rarity_chip(card) == {"category": "稀有度", "label": "传说"}
    assert rarity_chip(StubCard(tags={GameTag.RARITY: 0})) is None  # 值门
    assert rarity_chip(StubCard(tags={})) is None


def test_spell_school_chip_hit_and_gates():
    card = StubCard(tags={GameTag.SPELL_SCHOOL: 4})
    with patch(_RESOLVE, return_value="火焰"):
        assert spell_school_chip(card) == {"category": "法术派系", "label": "火焰"}
    assert spell_school_chip(StubCard(tags={GameTag.SPELL_SCHOOL: 0})) is None
    assert spell_school_chip(StubCard(tags={})) is None


# ── race_chip ─────────────────────────────────────────────────────────────


def test_race_chip_single_and_multiple():
    assert race_chip(StubCard(special_fields={
        "race": {"label": "种族", "type": "enum", "value": ["亡灵"]},
    })) == [{"category": "种族", "label": "亡灵"}]
    assert race_chip(StubCard(special_fields={
        "race": {"label": "种族", "type": "enum", "value": ["亡灵", "野兽"]},
    })) == [
        {"category": "种族", "label": "亡灵"},
        {"category": "种族", "label": "野兽"},
    ]


def test_race_chip_none_and_empty():
    assert race_chip(StubCard(special_fields={"race": None})) is None
    assert race_chip(StubCard(special_fields={
        "race": {"label": "种族", "type": "enum", "value": []},
    })) is None


# ── build_identity ───────────────────────────────────────────────────────


def test_build_identity_full_registry_order_and_css():
    """spec：顺序由 identity.py 注册序单方面决定——职业、系列、类型、稀有度、种族。"""
    card = StubCard(
        special_fields={
            "classes": {"label": "职业", "type": "enum", "value": ["法师"]},
            "race": {"label": "种族", "type": "enum", "value": ["亡灵"]},
        },
        set_info={"name": {"zhCN": "经典"}},
        tags={GameTag.CARD_TYPE: 4, GameTag.RARITY: 5},
    )
    with patch(_RESOLVE, side_effect=lambda tid, val: {202: "随从", 203: "传说"}.get(tid)):
        chips = build_identity(card)

    assert [(c["category"], c["label"]) for c in chips] == [
        ("职业", "法师"),
        ("系列", "经典"),
        ("类型", "随从"),
        ("稀有度", "传说"),
        ("种族", "亡灵"),
    ]
    assert [c["css_class"] for c in chips] == [
        "ic-class-法师", "ic-set", "ic-type-随从", "ic-rarity-传说", "ic-race-亡灵",
    ]


def test_build_identity_empty():
    assert build_identity(StubCard()) == []


def test_build_identity_multi_value_rules_flatten():
    """player_class/race 返回 list、其余返回 dict——build 统一展平进 chips。"""
    card = StubCard(special_fields={
        "classes": {"value": ["法师", "牧师"]},
    })
    chips = build_identity(card)
    assert [c["label"] for c in chips] == ["法师", "牧师"]


# ── _chip_class ────────────────────────────────────────────────────────────


def test_chip_class_prefixes():
    assert _chip_class("职业", "法师") == "ic-class-法师"
    assert _chip_class("类型", "随从") == "ic-type-随从"
    assert _chip_class("稀有度", "传说") == "ic-rarity-传说"
    assert _chip_class("种族", "亡灵") == "ic-race-亡灵"
    assert _chip_class("法术派系", "火焰") == "ic-school-火焰"


def test_chip_class_series_is_generic():
    """系列无 per-label 颜色——恒 ic-set。"""
    assert _chip_class("系列", "经典") == "ic-set"
    assert _chip_class("系列", "纳斯利亚堡的悬案") == "ic-set"


def test_chip_class_unknown_category():
    assert _chip_class("未知", "某某") == "ic--某某"
