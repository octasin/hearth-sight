"""Stat 属性行规则——默认注册表与 BG quest 注册表。

意图源: docs/specs/web/card_details/spec.md §派生属性 stats（十行条件表）+
stats.py 模块 docstring（BG quest/reward 双注册表互斥、OKLab 颜色）。
StubCard 是 stat 规则的 capability seam（规则只依赖 get_tag/exists/is_bg_minion）。
"""

import pytest
from src.server.api.card_details.display.stats import (
    build_stats,
    _apply_colors,
    _oklab_css,
)
from src.server.infra.game_tag import GameTag, CardType


class StubCard:
    """CardRecord 替身——stat 规则消费的三个能力。"""

    def __init__(self, tags=None, *, is_bg_minion=False):
        self._tags = dict(tags or {})
        self.is_bg_minion = is_bg_minion

    def get_tag(self, tag_id):
        return self._tags.get(tag_id, 0)

    def exists(self, tag_id):
        return tag_id in self._tags


def _labels(stats):
    return [s["label"] for s in stats]


# ── 颜色 ───────────────────────────────────────────────────────────────────


def test_apply_colors_three_l_levels():
    """同一 (a,b) 注入 bg/color/label_color 三个 L 值的 oklab CSS。"""
    stat = {"label": "费用", "value": 5, "ab": (0.1, 0.2)}
    result = _apply_colors(stat)
    assert result["bg"] == "oklab(0.950 0.100 0.200)"
    assert result["color"] == "oklab(0.500 0.100 0.200)"
    assert result["label_color"] == "oklab(0.250 0.100 0.200)"


def test_apply_colors_no_ab_untouched():
    """无 ab 的 stat 原样返回，不注入颜色。"""
    stat = {"label": "unknown", "value": 0}
    result = _apply_colors(stat)
    assert result == {"label": "unknown", "value": 0}
    assert "bg" not in result


def test_oklab_css_format():
    assert _oklab_css(0.5, 0.125, -0.0625) == "oklab(0.500 0.125 -0.062)"


# ── cost（spec：非 BG 随从）──────────────────────────────────────────────


def test_cost_non_bg_minion():
    card = StubCard({GameTag.COST: 5, GameTag.CARD_TYPE: CardType.MINION})
    stats = build_stats(card)
    cost = next(s for s in stats if s["label"] == "费用")
    assert cost["value"] == 5


def test_cost_spell_also_shown():
    """spec 条件是"非 BG 随从"——法术也显示费用（is_bg_minion 只对随从成立）。"""
    card = StubCard({GameTag.COST: 3, GameTag.CARD_TYPE: CardType.SPELL})
    stats = build_stats(card)
    assert "费用" in _labels(stats)


def test_cost_bg_minion_skipped():
    card = StubCard({GameTag.COST: 5, GameTag.CARD_TYPE: CardType.MINION}, is_bg_minion=True)
    assert "费用" not in _labels(build_stats(card))


# ── atk / health / armor（类型门 OR value>0）────────────────────────────


def test_atk_type_gate():
    """随从/武器/佣兵 ATK=0 也显示；法术 ATK=0 跳过（类型门独立于值）。"""
    for ctype, expected in [
        (CardType.MINION, True),
        (CardType.WEAPON, True),
        (CardType.MERCENARY, True),
        (CardType.SPELL, False),
    ]:
        card = StubCard({GameTag.ATK: 0, GameTag.CARD_TYPE: ctype})
        assert ("攻击力" in _labels(build_stats(card))) is expected, ctype


def test_atk_positive_value_passes_gate():
    """法术但 ATK > 0（临时增益类）→ 显示。"""
    card = StubCard({GameTag.ATK: 2, GameTag.CARD_TYPE: CardType.SPELL})
    assert "攻击力" in _labels(build_stats(card))


def test_health_type_gate():
    """英雄/随从/武器/地标/佣兵 HEALTH=0 也显示；法术 HEALTH=0 跳过。"""
    for ctype, expected in [
        (CardType.HERO, True),
        (CardType.MINION, True),
        (CardType.WEAPON, True),
        (CardType.LOCATION, True),
        (CardType.MERCENARY, True),
        (CardType.SPELL, False),
    ]:
        card = StubCard({GameTag.HEALTH: 0, GameTag.CARD_TYPE: ctype})
        assert ("生命值" in _labels(build_stats(card))) is expected, ctype


def test_health_positive_value_passes_gate():
    """法术但 HEALTH > 0（如临时生命类）→ 显示。"""
    card = StubCard({GameTag.HEALTH: 2, GameTag.CARD_TYPE: CardType.SPELL})
    assert "生命值" in _labels(build_stats(card))


def test_armor_hero_zero_still_shown():
    """spec：护甲条件 = 英雄 或 value > 0——英雄 0 甲也显示。"""
    card = StubCard({GameTag.ARMOR: 0, GameTag.CARD_TYPE: CardType.HERO})
    stats = build_stats(card)
    base = [s for s in stats if s["label"] == "护甲" and s.get("sublabel") is None]
    assert len(base) == 1 and base[0]["value"] == 0


def test_armor_non_hero_positive():
    card = StubCard({GameTag.ARMOR: 3, GameTag.CARD_TYPE: CardType.MINION})
    base = [s for s in build_stats(card) if s["label"] == "护甲" and not s.get("sublabel")]
    assert len(base) == 1 and base[0]["value"] == 3


def test_armor_non_hero_zero_skipped():
    card = StubCard({GameTag.ARMOR: 0, GameTag.CARD_TYPE: CardType.MINION})
    base = [s for s in build_stats(card) if s["label"] == "护甲" and not s.get("sublabel")]
    assert base == []


# ── 值 > 0 门（符文/酒馆等级/BG 双护甲）────────────────────────────────


@pytest.mark.parametrize("tag,label", [
    (GameTag.DK_BLOOD, "鲜血符文"),
    (GameTag.DK_FROST, "冰霜符文"),
    (GameTag.DK_UNHOLY, "邪恶符文"),
    (GameTag.TECH_LEVEL, "酒馆等级"),
    (GameTag.BG_LOW_ARMOR, "护甲"),
    (GameTag.BG_DUOS_ARMOR, "护甲"),
])
def test_positive_value_rules(tag, label):
    stats = build_stats(StubCard({tag: 2}))
    assert any(s["label"] == label and s["value"] == 2 for s in stats)


@pytest.mark.parametrize("tag,label", [
    (GameTag.DK_BLOOD, "鲜血符文"),
    (GameTag.DK_FROST, "冰霜符文"),
    (GameTag.DK_UNHOLY, "邪恶符文"),
    (GameTag.TECH_LEVEL, "酒馆等级"),
])
def test_zero_value_rules_skipped(tag, label):
    assert label not in _labels(build_stats(StubCard({tag: 0})))


@pytest.mark.parametrize("tag,sub", [
    (GameTag.BG_LOW_ARMOR, "bg<6k分"),
    (GameTag.BG_DUOS_ARMOR, "bg duos"),
])
def test_bg_armor_zero_skipped(tag, sub):
    stats = build_stats(StubCard({tag: 0}))
    assert sub not in {s.get("sublabel") for s in stats}


def test_bg_armor_sublabels():
    """BG 双护甲与基础护甲同名，靠 sublabel 区分。"""
    stats = build_stats(StubCard({GameTag.BG_LOW_ARMOR: 10, GameTag.BG_DUOS_ARMOR: 8}))
    subs = {s.get("sublabel"): s["value"] for s in stats if s["label"] == "护甲"}
    assert subs == {"bg<6k分": 10, "bg duos": 8}


def test_all_three_runes():
    card = StubCard({GameTag.DK_BLOOD: 1, GameTag.DK_FROST: 2, GameTag.DK_UNHOLY: 1})
    labels = set(_labels(build_stats(card)))
    assert {"鲜血符文", "冰霜符文", "邪恶符文"} <= labels


# ── BG quest/reward 注册表切换 ────────────────────────────────────────────


def test_quest_pool_switches_registry():
    """BG_QUEST_POOL 存在 → 只走 quest 注册表（默认规则全部跳过）。"""
    card = StubCard({GameTag.BG_QUEST_POOL: 1, GameTag.COST: 5, GameTag.ATK: 3})
    assert "费用" not in _labels(build_stats(card))
    assert "攻击力" not in _labels(build_stats(card))


def test_reward_pool_switches_registry():
    card = StubCard({GameTag.BG_REWARD_POOL: 1, GameTag.COST: 5})
    assert "费用" not in _labels(build_stats(card))


def test_quest_requirement():
    card = StubCard({GameTag.BG_QUEST_POOL: 1, GameTag.QUEST_PROGRESS_TOTAL: 100})
    req = next(s for s in build_stats(card) if s["label"] == "基础要求")
    assert req["value"] == 100


def test_quest_base_coefficient_pools():
    """quest 卡读 QUEST_BASE_COEFFICIENT，reward 卡读 REWARD_BASE_COEFFICIENT。"""
    quest = StubCard({GameTag.BG_QUEST_POOL: 1, GameTag.BG_QUEST_BASE_COEFFICIENT: 50})
    coeff = next(s for s in build_stats(quest) if s["label"] == "基础系数")
    assert coeff["value"] == 50

    reward = StubCard({GameTag.BG_REWARD_POOL: 1, GameTag.BG_REWARD_BASE_COEFFICIENT: 75})
    coeff = next(s for s in build_stats(reward) if s["label"] == "基础系数")
    assert coeff["value"] == 75


def test_quest_reward_weight_gate():
    has = StubCard({GameTag.BG_QUEST_POOL: 1, GameTag.BG_QUEST_REWARD_WEIGHT: 10})
    weight = next(s for s in build_stats(has) if s["label"] == "刷出权重")
    assert weight["value"] == 10

    zero = StubCard({GameTag.BG_QUEST_POOL: 1, GameTag.BG_QUEST_REWARD_WEIGHT: 0})
    assert "刷出权重" not in _labels(build_stats(zero))


def test_quest_tribe_coefficients():
    card = StubCard({
        GameTag.BG_QUEST_POOL: 1,
        GameTag.BG_QUEST_NO_UNDEAD: 5,
        GameTag.BG_QUEST_NO_DRAGON: 3,
        GameTag.BG_QUEST_NO_BEAST: 0,
    })
    labels = _labels(build_stats(card))
    assert "ban亡灵系数" in labels
    assert "ban龙系数" in labels
    assert "ban野兽系数" not in labels  # 0 值跳过


def test_default_rules_normal_card():
    card = StubCard({
        GameTag.COST: 3, GameTag.ATK: 2, GameTag.HEALTH: 4,
        GameTag.CARD_TYPE: CardType.MINION,
    })
    labels = _labels(build_stats(card))
    assert {"费用", "攻击力", "生命值"} <= set(labels)
    assert "基础要求" not in labels
