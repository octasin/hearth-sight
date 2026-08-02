"""Tests for display/stats.py — stat rule registration and build_stats.

Uses a StubCard class implementing the CardRecord interface needed by stat rules.
"""

import pytest
from src.server.api.card_details.display.stats import (
    build_stats,
    _apply_colors,
    _oklab_css,
)
from src.server.infra.game_tag import GameTag, CardType


# ── StubCard ──────────────────────────────────────────────────────────────


class StubCard:
    """Minimal CardRecord stub for stat rules.

    Supports: get_tag(), exists(), is_bg_minion.
    """

    def __init__(self, tags=None, *, is_bg_minion=False):
        self._tags = dict(tags or {})
        self.is_bg_minion = is_bg_minion

    def get_tag(self, tag_id):
        return self._tags.get(tag_id, 0)

    def exists(self, tag_id):
        return tag_id in self._tags


# ── _apply_colors ─────────────────────────────────────────────────────────


def test_apply_colors_injects_css():
    stat = {"label": "费用", "value": 5, "ab": (0.1, 0.2)}
    result = _apply_colors(stat)
    assert "bg" in result
    assert result["bg"].startswith("oklab(")
    assert "color" in result
    assert result["color"].startswith("oklab(")
    assert "label_color" in result
    assert result["label_color"].startswith("oklab(")


def test_apply_colors_no_ab():
    """Stat without ab is returned unchanged (except dict copy)."""
    stat = {"label": "unknown", "value": 0}
    result = _apply_colors(stat)
    assert "bg" not in result
    assert "color" not in result
    assert result["label"] == "unknown"


def test_oklab_css_format():
    """Use values with unambiguous fixed-point rounding."""
    css = _oklab_css(0.5, 0.125, -0.0625)
    assert css == "oklab(0.500 0.125 -0.062)"


# ── cost (费用) ───────────────────────────────────────────────────────────


def test_cost_normal_minion():
    """Non-BG minion with COST tag → shows cost stat."""
    card = StubCard({GameTag.COST: 5, GameTag.CARD_TYPE: CardType.MINION})
    stats = build_stats(card)
    cost_stat = next(s for s in stats if s["label"] == "费用")
    assert cost_stat["value"] == 5


def test_cost_bg_minion_skipped():
    """BG minion → cost stat is skipped (returns None)."""
    card = StubCard({GameTag.COST: 5, GameTag.CARD_TYPE: CardType.MINION}, is_bg_minion=True)
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    assert "费用" not in labels


# ── atk (攻击力) ──────────────────────────────────────────────────────────


def test_atk_minion():
    """Minion shows attack."""
    card = StubCard({GameTag.ATK: 3, GameTag.CARD_TYPE: CardType.MINION})
    stats = build_stats(card)
    atk = next(s for s in stats if s["label"] == "攻击力")
    assert atk["value"] == 3


def test_atk_weapon():
    """Weapon shows attack."""
    card = StubCard({GameTag.ATK: 2, GameTag.CARD_TYPE: CardType.WEAPON})
    stats = build_stats(card)
    atk = next(s for s in stats if s["label"] == "攻击力")
    assert atk["value"] == 2


def test_atk_spell_zero():
    """Spell with ATK=0 is skipped."""
    card = StubCard({GameTag.ATK: 0, GameTag.CARD_TYPE: CardType.SPELL})
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    assert "攻击力" not in labels


def test_atk_mercenary():
    """Mercenary shows attack."""
    card = StubCard({GameTag.ATK: 5, GameTag.CARD_TYPE: CardType.MERCENARY})
    stats = build_stats(card)
    atk = next(s for s in stats if s["label"] == "攻击力")
    assert atk["value"] == 5


# ── health (生命值) ───────────────────────────────────────────────────────


def test_health_minion():
    """Minion shows health."""
    card = StubCard({GameTag.HEALTH: 4, GameTag.CARD_TYPE: CardType.MINION})
    stats = build_stats(card)
    hp = next(s for s in stats if s["label"] == "生命值")
    assert hp["value"] == 4


def test_health_hero():
    """Hero shows health."""
    card = StubCard({GameTag.HEALTH: 30, GameTag.CARD_TYPE: CardType.HERO})
    stats = build_stats(card)
    hp = next(s for s in stats if s["label"] == "生命值")
    assert hp["value"] == 30


def test_health_spell_zero():
    """Spell with HEALTH=0 is skipped."""
    card = StubCard({GameTag.HEALTH: 0, GameTag.CARD_TYPE: CardType.SPELL})
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    assert "生命值" not in labels


def test_health_location():
    """Location shows health (durability)."""
    card = StubCard({GameTag.HEALTH: 3, GameTag.CARD_TYPE: CardType.LOCATION})
    stats = build_stats(card)
    hp = next(s for s in stats if s["label"] == "生命值")
    assert hp["value"] == 3


# ── armor (护甲) ──────────────────────────────────────────────────────────


def test_armor_hero():
    """Hero shows armor (even if 0)."""
    card = StubCard({GameTag.ARMOR: 5, GameTag.CARD_TYPE: CardType.HERO})
    stats = build_stats(card)
    arm = next(s for s in stats if s["label"] == "护甲" and s.get("sublabel") is None)
    assert arm["value"] == 5


def test_armor_non_hero_zero():
    """Non-hero with ARMOR=0 is skipped."""
    card = StubCard({GameTag.ARMOR: 0, GameTag.CARD_TYPE: CardType.MINION})
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    # "护甲" may appear from bg_low_armor or bg_duos_armor, but not the base armor stat
    base_armors = [s for s in stats if s["label"] == "护甲" and s.get("sublabel") is None]
    assert len(base_armors) == 0


# ── tech_level (酒馆等级) ─────────────────────────────────────────────────


def test_tech_level_has():
    """Card with TECH_LEVEL > 0 shows the stat."""
    card = StubCard({GameTag.TECH_LEVEL: 3})
    stats = build_stats(card)
    tl = next(s for s in stats if s["label"] == "酒馆等级")
    assert tl["value"] == 3


def test_tech_level_zero():
    """Card without TECH_LEVEL → no stat."""
    card = StubCard({})
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    assert "酒馆等级" not in labels


# ── runes (符文) ──────────────────────────────────────────────────────────


def test_blood_rune():
    card = StubCard({GameTag.DK_BLOOD: 2})
    stats = build_stats(card)
    rune = next(s for s in stats if s["label"] == "鲜血符文")
    assert rune["value"] == 2


def test_blood_rune_zero():
    card = StubCard({GameTag.DK_BLOOD: 0})
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    assert "鲜血符文" not in labels


def test_frost_rune():
    card = StubCard({GameTag.DK_FROST: 1})
    stats = build_stats(card)
    rune = next(s for s in stats if s["label"] == "冰霜符文")
    assert rune["value"] == 1


def test_unholy_rune():
    card = StubCard({GameTag.DK_UNHOLY: 3})
    stats = build_stats(card)
    rune = next(s for s in stats if s["label"] == "邪恶符文")
    assert rune["value"] == 3


def test_all_three_runes():
    """Card with all three runes shows all three stats."""
    card = StubCard({
        GameTag.DK_BLOOD: 1,
        GameTag.DK_FROST: 2,
        GameTag.DK_UNHOLY: 1,
    })
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    assert "鲜血符文" in labels
    assert "冰霜符文" in labels
    assert "邪恶符文" in labels


# ── BG armor variants ─────────────────────────────────────────────────────


def test_bg_low_armor():
    card = StubCard({GameTag.BG_LOW_ARMOR: 10})
    stats = build_stats(card)
    arm = next(s for s in stats if s["label"] == "护甲" and s.get("sublabel") == "bg<6k分")
    assert arm["value"] == 10


def test_bg_low_armor_zero():
    card = StubCard({GameTag.BG_LOW_ARMOR: 0})
    stats = build_stats(card)
    low = [s for s in stats if s.get("sublabel") == "bg<6k分"]
    assert len(low) == 0


def test_bg_duos_armor():
    card = StubCard({GameTag.BG_DUOS_ARMOR: 8})
    stats = build_stats(card)
    arm = next(s for s in stats if s["label"] == "护甲" and s.get("sublabel") == "bg duos")
    assert arm["value"] == 8


# ── BG quest/reward stats ─────────────────────────────────────────────────


def test_bg_quest_pool_triggers_quest_rules():
    """Card with BG_QUEST_POOL uses the quest registry."""
    card = StubCard({GameTag.BG_QUEST_POOL: 1})
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    # Quest pool should trigger quest rules, not default rules
    assert "费用" not in labels  # default cost rule skipped


def test_bg_reward_pool_triggers_quest_rules():
    """Card with BG_REWARD_POOL uses the quest registry."""
    card = StubCard({GameTag.BG_REWARD_POOL: 1})
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    assert "费用" not in labels


def test_quest_requirement():
    """Card with BG_QUEST_POOL shows quest requirement stat."""
    card = StubCard({
        GameTag.BG_QUEST_POOL: 1,
        GameTag.QUEST_PROGRESS_TOTAL: 100,
    })
    stats = build_stats(card)
    req = next(s for s in stats if s["label"] == "基础要求")
    assert req["value"] == 100


def test_quest_base_coefficient_quest():
    """Quest card uses BG_QUEST_BASE_COEFFICIENT."""
    card = StubCard({
        GameTag.BG_QUEST_POOL: 1,
        GameTag.BG_QUEST_BASE_COEFFICIENT: 50,
    })
    stats = build_stats(card)
    coeff = next(s for s in stats if s["label"] == "基础系数")
    assert coeff["value"] == 50


def test_quest_base_coefficient_reward():
    """Reward card uses BG_REWARD_BASE_COEFFICIENT."""
    card = StubCard({
        GameTag.BG_REWARD_POOL: 1,
        GameTag.BG_REWARD_BASE_COEFFICIENT: 75,
    })
    stats = build_stats(card)
    coeff = next(s for s in stats if s["label"] == "基础系数")
    assert coeff["value"] == 75


def test_quest_reward_weight():
    """Card with BG_QUEST_REWARD_WEIGHT shows weight stat."""
    card = StubCard({
        GameTag.BG_QUEST_POOL: 1,
        GameTag.BG_QUEST_REWARD_WEIGHT: 10,
    })
    stats = build_stats(card)
    weight = next(s for s in stats if s["label"] == "刷出权重")
    assert weight["value"] == 10


def test_quest_reward_weight_zero():
    """BG_QUEST_REWARD_WEIGHT=0 → no stat."""
    card = StubCard({
        GameTag.BG_QUEST_POOL: 1,
        GameTag.BG_QUEST_REWARD_WEIGHT: 0,
    })
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    assert "刷出权重" not in labels


def test_quest_tribe_coefficient():
    """Tribe ban coefficients appear for non-zero values."""
    card = StubCard({
        GameTag.BG_QUEST_POOL: 1,
        GameTag.BG_QUEST_NO_UNDEAD: 5,
        GameTag.BG_QUEST_NO_DRAGON: 3,
    })
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    assert "ban亡灵系数" in labels
    assert "ban龙系数" in labels


def test_quest_tribe_coefficient_zero():
    """Zero tribe ban coefficient is skipped."""
    card = StubCard({
        GameTag.BG_QUEST_POOL: 1,
        GameTag.BG_QUEST_NO_UNDEAD: 0,
    })
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    assert "ban亡灵系数" not in labels


def test_default_rules_normal_card():
    """Card without BG quest/reward gets default rules."""
    card = StubCard({
        GameTag.COST: 3,
        GameTag.ATK: 2,
        GameTag.HEALTH: 4,
        GameTag.CARD_TYPE: CardType.MINION,
    })
    stats = build_stats(card)
    labels = [s["label"] for s in stats]
    assert "费用" in labels
    assert "攻击力" in labels
    assert "生命值" in labels
    # No quest-only stats
    assert "基础要求" not in labels
