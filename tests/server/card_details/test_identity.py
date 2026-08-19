"""Tests for display/identity.py — identity chip rules and build_identity.

Uses a StubCard + mock for tag_enum-dependent _resolve calls.
"""

from unittest.mock import patch

import pytest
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


# ── Stub helpers ──────────────────────────────────────────────────────────


class StubSpecial:
    """Fake SpecialFields accessor — returns pre-configured dicts."""

    def __init__(self, fields=None):
        self._fields = dict(fields or {})

    def __getitem__(self, key):
        return self._fields.get(key)

    def get(self, key):
        return self._fields.get(key)


class StubCard:
    """Minimal CardRecord stub for identity rules.

    Supports: special, set_info, has_tag, get_tag.
    """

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
    """Single class → list with one chip dict."""
    card = StubCard(special_fields={
        "classes": {"label": "职业", "type": "enum", "value": ["法师"]},
    })
    result = player_class(card)
    assert result == [{"category": "职业", "label": "法师"}]


def test_player_class_multiple():
    """Multi-class → list with multiple chip dicts."""
    card = StubCard(special_fields={
        "classes": {"label": "职业", "type": "bitfield", "value": ["法师", "牧师"]},
    })
    result = player_class(card)
    assert len(result) == 2
    assert {"category": "职业", "label": "法师"} in result
    assert {"category": "职业", "label": "牧师"} in result


def test_player_class_none():
    """special["classes"] is None → returns None."""
    card = StubCard(special_fields={"classes": None})
    assert player_class(card) is None


def test_player_class_empty_value():
    """special["classes"] has empty value list → returns None."""
    card = StubCard(special_fields={
        "classes": {"label": "职业", "type": "enum", "value": []},
    })
    assert player_class(card) is None


def test_player_class_missing():
    """special has no "classes" key → returns None."""
    card = StubCard(special_fields={})
    assert player_class(card) is None


# ── card_set_chip ─────────────────────────────────────────────────────────


def test_card_set_with_name():
    """set_info with zhCN name → returns chip."""
    card = StubCard(set_info={
        "name": {"zhCN": "经典", "enUS": "Classic"},
    })
    result = card_set_chip(card)
    assert result == {"category": "系列", "label": "经典"}


def test_card_set_no_set_info():
    """set_info is None → returns None."""
    card = StubCard(set_info=None)
    assert card_set_chip(card) is None


def test_card_set_empty_name():
    """set_info has no name → returns None."""
    card = StubCard(set_info={"name": {}})
    assert card_set_chip(card) is None


def test_card_set_name_not_dict():
    """set_info name is not a dict → returns None."""
    card = StubCard(set_info={"name": "classic"})
    # code does: label = name.get("zhCN", "") if isinstance(name, dict) else ""
    # so label="" → returns None
    assert card_set_chip(card) is None


# ── card_type_chip ───────────────────────────────────────────────────────


def test_card_type_has_tag():
    """Card with CARD_TYPE tag → chip returned (label from _resolve)."""
    card = StubCard(tags={GameTag.CARD_TYPE: 4})  # 4 = MINION
    with patch("src.server.api.card_details.display.identity.resolve_tag_label",
               return_value="随从"):
        result = card_type_chip(card)
    assert result == {"category": "类型", "label": "随从"}


def test_card_type_no_tag():
    """Card without CARD_TYPE → returns None."""
    card = StubCard(tags={})
    result = card_type_chip(card)
    assert result is None


def test_card_type_resolve_returns_none():
    """_resolve returns None → chip returns None."""
    card = StubCard(tags={GameTag.CARD_TYPE: 4})
    with patch("src.server.api.card_details.display.identity.resolve_tag_label",
               return_value=None):
        result = card_type_chip(card)
    assert result is None


# ── rarity_chip ───────────────────────────────────────────────────────────


def test_rarity_has():
    """Card with RARITY > 0 → chip returned."""
    card = StubCard(tags={GameTag.RARITY: 5})  # 5 = LEGENDARY
    with patch("src.server.api.card_details.display.identity.resolve_tag_label",
               return_value="传说"):
        result = rarity_chip(card)
    assert result == {"category": "稀有度", "label": "传说"}


def test_rarity_zero():
    """RARITY = 0 → returns None."""
    card = StubCard(tags={GameTag.RARITY: 0})
    result = rarity_chip(card)
    assert result is None


def test_rarity_missing():
    """No RARITY tag → get_tag returns 0 → returns None."""
    card = StubCard(tags={})
    result = rarity_chip(card)
    assert result is None


# ── race_chip ─────────────────────────────────────────────────────────────


def test_race_single():
    """Single race → list with one chip."""
    card = StubCard(special_fields={
        "race": {"label": "种族", "type": "enum", "value": ["亡灵"]},
    })
    result = race_chip(card)
    assert result == [{"category": "种族", "label": "亡灵"}]


def test_race_multiple():
    """Multiple races → list with multiple chips."""
    card = StubCard(special_fields={
        "race": {"label": "种族", "type": "enum", "value": ["亡灵", "野兽"]},
    })
    result = race_chip(card)
    assert len(result) == 2
    assert {"category": "种族", "label": "亡灵"} in result
    assert {"category": "种族", "label": "野兽"} in result


def test_race_none():
    """special["race"] is None → returns None."""
    card = StubCard(special_fields={"race": None})
    assert race_chip(card) is None


def test_race_empty():
    """special["race"] has empty value → returns None."""
    card = StubCard(special_fields={
        "race": {"label": "种族", "type": "enum", "value": []},
    })
    assert race_chip(card) is None


# ── spell_school_chip ─────────────────────────────────────────────────────


def test_spell_school_has():
    """Card with SPELL_SCHOOL > 0 → chip returned."""
    card = StubCard(tags={GameTag.SPELL_SCHOOL: 4})  # 4 = FIRE?
    with patch("src.server.api.card_details.display.identity.resolve_tag_label",
               return_value="火焰"):
        result = spell_school_chip(card)
    assert result == {"category": "法术派系", "label": "火焰"}


def test_spell_school_zero():
    """SPELL_SCHOOL = 0 → returns None."""
    card = StubCard(tags={GameTag.SPELL_SCHOOL: 0})
    result = spell_school_chip(card)
    assert result is None


def test_spell_school_missing():
    """No SPELL_SCHOOL → returns None."""
    card = StubCard(tags={})
    result = spell_school_chip(card)
    assert result is None


# ── build_identity ───────────────────────────────────────────────────────


def test_build_identity_multiple_chips():
    """build_identity collects chips from all rules and adds css_class."""
    card = StubCard(
        special_fields={
            "classes": {"label": "职业", "type": "enum", "value": ["法师"]},
            "race": {"label": "种族", "type": "enum", "value": ["亡灵"]},
        },
        set_info={"name": {"zhCN": "经典"}},
        tags={
            GameTag.CARD_TYPE: 4,
            GameTag.RARITY: 5,
        },
    )

    with patch("src.server.api.card_details.display.identity.resolve_tag_label") as mock_resolve:
        mock_resolve.side_effect = lambda tid, val: {
            202: "随从",
            203: "传说",
        }.get(tid)
        chips = build_identity(card)

    # Should have multiple chips
    assert len(chips) >= 4  # class, set, type, rarity, possibly race

    categories = {c["category"] for c in chips}
    assert "职业" in categories
    assert "系列" in categories
    assert "类型" in categories
    assert "稀有度" in categories

    # Every chip should have css_class key
    for c in chips:
        assert "css_class" in c, f"chip {c} missing css_class"
        assert c["css_class"].startswith("ic-")


def test_build_identity_series_fallback():
    """系列 chips get generic ic-set class (no per-label color)."""
    card = StubCard(set_info={"name": {"zhCN": "经典"}})
    chips = build_identity(card)
    series_chip = next(c for c in chips if c["category"] == "系列")
    assert series_chip["css_class"] == "ic-set"


def test_build_identity_empty():
    """Card with no identity info → empty list."""
    card = StubCard()
    chips = build_identity(card)
    assert chips == []


def test_build_identity_class_color():
    """Class chips get CSS class with ic-class- prefix."""
    card = StubCard(special_fields={
        "classes": {"label": "职业", "type": "enum", "value": ["法师"]},
    })
    chips = build_identity(card)
    mage = next(c for c in chips if c["label"] == "法师")
    assert mage["css_class"] == "ic-class-法师"


def test_build_identity_race_color():
    """Race chips get CSS class with ic-race- prefix."""
    card = StubCard(special_fields={
        "race": {"label": "种族", "type": "enum", "value": ["亡灵"]},
    })
    chips = build_identity(card)
    undead = next(c for c in chips if c["label"] == "亡灵")
    assert undead["css_class"] == "ic-race-亡灵"


def test_build_identity_type_color():
    """Type chips get CSS class with ic-type- prefix."""
    card = StubCard(tags={GameTag.CARD_TYPE: 4})
    with patch("src.server.api.card_details.display.identity.resolve_tag_label",
               return_value="随从"):
        chips = build_identity(card)
    minion = next(c for c in chips if c["label"] == "随从")
    assert minion["css_class"] == "ic-type-随从"


# ── _chip_class ────────────────────────────────────────────────────────────


def test_chip_class_normal():
    """Normal category gets ic-{prefix}-{label}."""
    assert _chip_class("职业", "法师") == "ic-class-法师"
    assert _chip_class("类型", "随从") == "ic-type-随从"
    assert _chip_class("稀有度", "传说") == "ic-rarity-传说"
    assert _chip_class("种族", "亡灵") == "ic-race-亡灵"
    assert _chip_class("法术派系", "火焰") == "ic-school-火焰"


def test_chip_class_set():
    """系列 category always returns ic-set regardless of label."""
    assert _chip_class("系列", "经典") == "ic-set"
    assert _chip_class("系列", "纳斯利亚堡的悬案") == "ic-set"


def test_chip_class_unknown_category():
    """Unknown category returns ic--{label} (empty prefix)."""
    result = _chip_class("未知", "某某")
    assert result == "ic--某某"
