"""search parser——string[][] → Groups[Condition] 解析。

意图源: docs/specs/web/search/condition.md（Condition 数据结构 + NumberAtom/
LabelAtom/StringAtom 判例表逐条对应）+ spec.md §模块划分。legacy 覆盖极高
（条件类型全集/scope 展开/取反传播/错误处理/hop 语法含引号保护）——原样
保留；字段名与标签值经 conftest 受控 registry 套件钉死（原依赖真
tag_registry 三写者活数据，改文案即漂移）；hop_names fixture 并入套件。
"""

import pytest
from src.server.search.condition import LabelAtom, NumberAtom, StringAtom
from src.server.search.parser import (
    _parse_boolean_value,
    _parse_label_value,
    _parse_string_value,
    parse,
    parse_number_value,
)


# ── Fulltext ──────────────────────────────────────────────────────────


def test_fulltext_simple():
    groups, diag = parse([["火球"]])
    assert diag["applied"] == 1
    assert diag["rejected"] == 0
    assert groups[0][0]["type"] == "fulltext"
    assert groups[0][0]["value"] == "火球"


def test_fulltext_with_special_chars():
    """引号是边界标记，不进入值。"""
    groups, diag = parse([['"火球 寒冰"']])
    assert diag["applied"] == 1
    assert groups[0][0]["value"] == '火球 寒冰'

def test_fulltext_quotes_stripped():
    """中文引号也去掉。"""
    groups, diag = parse([['\u201c火球 寒冰\u201d']])
    assert diag["applied"] == 1
    assert groups[0][0]["value"] == '火球 寒冰'

def test_string_value_quotes_stripped():
    """field:value 中 value 的引号被去掉。"""
    groups, diag = parse([['名称:"火球术"']])
    assert diag["applied"] == 1
    cond = groups[0][0]
    assert cond["type"] == "card_asset.locale_string"
    assert cond["values"][0][0]["value"] == "火球术"

def test_label_value_quotes_stripped():
    """label 值中的引号被去掉。"""
    groups, diag = parse([['职业:"法师|牧师"']])
    assert diag["applied"] == 1
    cond = groups[0][0]
    assert cond["type"] == "special.classes"
    assert cond["values"][0][0]["labels"] == ["法师", "牧师"]

def test_string_value_negated_quotes():
    """!+引号: 先识别 !，再去引号。"""
    groups, diag = parse([['描述:!"战吼"']])
    assert diag["applied"] == 1
    cond = groups[0][0]
    assert cond["values"][0][0]["negated"] == True
    assert cond["values"][0][0]["value"] == "战吼"

# ── Tag number ────────────────────────────────────────────────────────


def test_tag_number_simple():
    groups, diag = parse([["费用:5"]])
    assert diag["applied"] == 1
    c = groups[0][0]
    assert c["type"] == "tag.number"
    assert c["tag_id"] == 48
    assert c["values"] == (({"op": "in", "negated": False, "values": [5]},),)


def test_tag_number_gt():
    groups, diag = parse([["费用:>5"]])
    c = groups[0][0]
    assert c["values"] == (({"op": "gt", "negated": False, "value": 5},),)


def test_tag_number_range():
    groups, diag = parse([["费用:1~3"]])
    c = groups[0][0]
    assert c["values"] == (({"op": "between", "negated": False, "low": 1, "high": 3},),)


def test_tag_number_multi():
    groups, diag = parse([["费用:1|3|5"]])
    c = groups[0][0]
    assert c["values"] == (({"op": "in", "negated": False, "values": [1, 3, 5]},),)


def test_tag_number_negated():
    groups, diag = parse([["费用:!5"]])
    c = groups[0][0]
    assert c["values"] == (({"op": "in", "negated": True, "values": [5]},),)


def test_tag_number_null():
    groups, diag = parse([["费用:null"]])
    c = groups[0][0]
    assert c["values"] == (({"op": "in", "negated": False, "values": [None]},),)


def test_tag_number_multi_with_null():
    groups, diag = parse([["费用:1|3|null"]])
    c = groups[0][0]
    assert c["values"] == (({"op": "in", "negated": False, "values": [1, 3, None]},),)


# ── Tag enum ──────────────────────────────────────────────────────────


def test_tag_enum():
    groups, diag = parse([["稀有度:传说"]])
    assert diag["applied"] == 1
    c = groups[0][0]
    assert c["type"] == "tag.enum"
    assert c["tag_id"] == 203
    assert c["values"] == (({"negated": False, "labels": ["传说"]},),)


def test_tag_enum_multi():
    groups, diag = parse([["法术派系:火焰|冰霜"]])
    c = groups[0][0]
    assert c["type"] == "tag.enum"
    assert c["values"] == (({"negated": False, "labels": ["火焰", "冰霜"]},),)


def test_tag_enum_negated():
    groups, diag = parse([["稀有度:!传说"]])
    c = groups[0][0]
    assert c["values"] == (({"negated": True, "labels": ["传说"]},),)


# ── Tag boolean ───────────────────────────────────────────────────────


def test_tag_boolean_true():
    groups, diag = parse([["嘲讽:true"]])
    c = groups[0][0]
    assert c["type"] == "tag.boolean"
    assert c["value"] is True


def test_tag_boolean_false():
    groups, diag = parse([["嘲讽:false"]])
    c = groups[0][0]
    assert c["value"] is False


# ── Tag raw ───────────────────────────────────────────────────────────


def test_tag_raw_number():
    groups, diag = parse([["tag48:3"]])
    c = groups[0][0]
    assert c["type"] == "tag_raw.number"
    assert c["tag_id"] == 48


# ── Card asset ────────────────────────────────────────────────────────


def test_card_asset_locale_string():
    groups, diag = parse([["名称:=火球术"]])
    c = groups[0][0]
    assert c["type"] == "card_asset.locale_string"
    assert c["db_column"] == "m_name"
    assert c["values"] == (({"format": "exact", "negated": False, "value": "火球术"},),)


def test_card_asset_string_exact():
    groups, diag = parse([["获取方式:=开包"]])
    c = groups[0][0]
    assert c["type"] == "card_asset.locale_string"
    assert c["values"] == (({"format": "exact", "negated": False, "value": "开包"},),)


def test_card_asset_regex():
    groups, diag = parse([["名称:/\\d+/"]])
    c = groups[0][0]
    assert c["values"] == (({"format": "regex", "negated": False, "value": "\\d+"},),)


def test_card_asset_bare_column():
    groups, diag = parse([["m_id:528"]])
    c = groups[0][0]
    assert c["type"] == "card_asset.number"
    assert c["db_column"] == "m_ID"


def test_card_asset_locale_suffix():
    groups, diag = parse([["名称.enUS:Fireball"]])
    c = groups[0][0]
    assert c["type"] == "card_asset.locale_string"
    assert c.get("locale") == "enus"


# ── Special ────────────────────────────────────────────────────────────


def test_special_race():
    groups, diag = parse([["种族:鱼人"]])
    c = groups[0][0]
    assert c["type"] == "special.race"
    assert c["values"] == (({"negated": False, "labels": ["鱼人"]},),)


def test_special_classes():
    groups, diag = parse([["职业:法师"]])
    c = groups[0][0]
    assert c["type"] == "special.classes"
    assert c["values"] == (({"negated": False, "labels": ["法师"]},),)


def test_label_unknown_rejected():
    """不认识的标签被剔除并产生 warning。"""
    groups, diag = parse([["职业:法尸"]])
    assert diag["rejected"] >= 1
    assert len(diag["warnings"]) >= 1
    assert "法尸" in diag["warnings"][0]["reason"]


def test_label_unknown_filtered_keep_valid():
    """混入无效标签时，有效标签保留。"""
    groups, diag = parse([["职业:法师|法尸"]])
    assert diag["warnings"]
    c = groups[0][0]
    assert c["values"][0][0]["labels"] == ["法师"]


def test_label_all_unknown_drops_condition():
    """全部标签无效 → 条件被丢弃。"""
    groups, diag = parse([["职业:法尸"]])
    # 条件被完全丢弃，groups 为空
    assert len(groups) == 0 or all(
        c["type"] != "special.classes" for g in groups for c in g
    )


def test_tag_enum_unknown_label():
    """tag.enum 的无效标签也被验证。"""
    groups, diag = parse([["稀有度:不存在的稀有度"]])
    assert diag["rejected"] >= 1


def test_label_quote_space_invalid():
    """"战 士" 含空格，去引号后也视为无效标签。"""
    groups, diag = parse([["职业:!\"战 士\""]])
    assert diag["rejected"] >= 1


def test_special_keywords():
    groups, diag = parse([["关键字:嘲讽"]])
    c = groups[0][0]
    assert c["type"] == "special.keywords"


def test_special_ref_keywords():
    groups, diag = parse([["引用关键字:战吼"]])
    c = groups[0][0]
    assert c["type"] == "special.ref_keywords"


def test_special_set():
    groups, diag = parse([["扩展包:贫瘠之地的锤炼"]])
    c = groups[0][0]
    assert c["type"] == "special.set"


def test_special_standard():
    groups, diag = parse([["标准模式:true"]])
    c = groups[0][0]
    assert c["type"] == "special.standard"
    assert c["value"] is True


def test_special_wild():
    groups, diag = parse([["狂野模式:false"]])
    c = groups[0][0]
    assert c["type"] == "special.wild"
    assert c["value"] is False


def test_special_plain_text():
    groups, diag = parse([["描述:战吼"]])
    c = groups[0][0]
    assert c["type"] == "special.plain_text"
    assert c["values"] == (({"format": "substring", "negated": False, "value": "战吼"},),)


# ── Composite ─────────────────────────────────────────────────────────


def test_composite():
    groups, diag = parse([["酒馆·种族绑定:鱼人"]])
    c = groups[0][0]
    assert c["type"] == "composite.label"
    assert c["composite"] == "酒馆·种族绑定"


# ── Scope ──────────────────────────────────────────────────────────────


def test_scope_numeric_or_and():
    """判例：`「1|2 >5」` → OR 跨 group 两分支；`「1|2&<5」` → AND 同 group
    两条 condition（scope 的 & 展开为独立 condition，非单 condition 内层
    atom 组——condition.md 判例表示已按实现修正）。"""
    groups, diag = parse([['费用:「1|2 >5」']])
    assert diag["applied"] == 1
    assert len(groups) == 2
    assert groups[0][0]["values"] == (({"op": "in", "negated": False, "values": [1, 2]},),)
    assert groups[1][0]["values"] == (({"op": "gt", "negated": False, "value": 5},),)

    groups2, _ = parse([['费用:「1|2&<5」']])
    assert len(groups2) == 1
    assert len(groups2[0]) == 2  # 同 group 两条 condition = AND
    assert groups2[0][0]["values"] == (({"op": "in", "negated": False, "values": [1, 2]},),)
    assert groups2[0][1]["values"] == (({"op": "lt", "negated": False, "value": 5},),)


def test_scope_label_fullwidth_negation_combo():
    """判例：`「！牧师 ！法师&！战士」` → 全角 ！ 在 scope 内逐 atom 取反；
    空格 OR 跨 group、& 同 group 两条 condition。"""
    groups, diag = parse([['职业:「！牧师 ！法师&！战士」']])
    assert diag["applied"] == 1
    assert len(groups) == 2
    assert groups[0][0]["values"] == (({"negated": True, "labels": ["牧师"]},),)
    assert len(groups[1]) == 2
    assert groups[1][0]["values"] == (({"negated": True, "labels": ["法师"]},),)
    assert groups[1][1]["values"] == (({"negated": True, "labels": ["战士"]},),)


def test_scope_simple():
    groups, diag = parse([['种族:「鱼人 野兽」']])
    assert diag["applied"] == 1
    # scope OR expands: (鱼人) OR (野兽)
    assert len(groups) == 2
    assert groups[0][0]["values"] == (({"negated": False, "labels": ["鱼人"]},),)
    assert groups[1][0]["values"] == (({"negated": False, "labels": ["野兽"]},),)


def test_scope_and():
    groups, diag = parse([['种族:「鱼人&野兽」']])
    # scope AND: (鱼人 AND 野兽) — single group with two conditions
    assert len(groups) == 1
    assert len(groups[0]) == 2


def test_scope_mixed():
    groups, diag = parse([['种族:「鱼人 野兽&元素」']])
    # (鱼人) OR (野兽 AND 元素)
    assert len(groups) == 2
    assert len(groups[0]) == 1  # 鱼人 alone
    assert len(groups[1]) == 2  # 野兽 AND 元素


def test_scope_negated():
    groups, diag = parse([['职业:!「法师 牧师」']])
    # Both classes negated
    all_vals = []
    for g in groups:
        for c in g:
            for atom_group in c["values"]:
                for a in atom_group:
                    all_vals.append(a["negated"])
    assert all(v is True for v in all_vals)


# ── OR / AND structure ────────────────────────────────────────────────


def test_or_groups():
    groups, diag = parse([["火球"], ["寒冰箭"]])
    assert len(groups) == 2  # Two OR groups
    assert groups[0][0]["value"] == "火球"
    assert groups[1][0]["value"] == "寒冰箭"


def test_and_groups():
    groups, diag = parse([["费用:>5", "稀有度:传说"]])
    assert len(groups) == 1  # One AND group
    assert len(groups[0]) == 2


# ── Error handling ─────────────────────────────────────────────────────


def test_unknown_field():
    groups, diag = parse([["未知字段:值"]])
    assert diag["rejected"] == 1
    assert diag["applied"] == 0
    assert len(groups) == 0


def test_empty_value():
    groups, diag = parse([["费用:"]])
    assert diag["rejected"] == 1


def test_invalid_number():
    groups, diag = parse([["费用:abc"]])
    assert diag["rejected"] == 1


def test_mixed_valid_invalid():
    groups, diag = parse([["费用:>5", "未知:值"]])
    assert diag["applied"] == 1
    assert diag["rejected"] == 1
    assert len(groups) == 1
    assert len(groups[0]) == 1  # Only the valid condition


# ── parse_number_value ─────────────────────────────────────────────────


def test_number_value_simple():
    atoms = parse_number_value("5")
    assert len(atoms) == 1
    assert atoms[0]["op"] == "in"
    assert atoms[0]["negated"] is False
    assert atoms[0]["values"] == [5]


def test_number_value_negated():
    atoms = parse_number_value("!5")
    assert atoms[0]["negated"] is True
    assert atoms[0]["values"] == [5]


def test_number_value_fullwidth_negate():
    atoms = parse_number_value("\uff015")
    assert atoms[0]["negated"] is True


def test_number_value_gt():
    atoms = parse_number_value(">5")
    assert atoms[0]["op"] == "gt"
    assert atoms[0]["value"] == 5
    assert atoms[0]["negated"] is False


def test_number_value_gte():
    atoms = parse_number_value(">=10")
    assert atoms[0]["op"] == "gte"
    assert atoms[0]["value"] == 10


def test_number_value_lt():
    atoms = parse_number_value("<3")
    assert atoms[0]["op"] == "lt"


def test_number_value_lte():
    atoms = parse_number_value("<=100")
    assert atoms[0]["op"] == "lte"


def test_number_value_negated_gt():
    atoms = parse_number_value("!>5")
    assert atoms[0]["op"] == "gt"
    assert atoms[0]["negated"] is True


def test_number_value_multi_merged():
    atoms = parse_number_value("1|3|5")
    assert len(atoms) == 1
    assert atoms[0]["op"] == "in"
    assert atoms[0]["values"] == [1, 3, 5]


def test_number_value_between():
    atoms = parse_number_value("1~3")
    assert atoms[0]["op"] == "between"
    assert atoms[0]["low"] == 1
    assert atoms[0]["high"] == 3


def test_number_value_negated_between():
    atoms = parse_number_value("!1~3")
    assert atoms[0]["op"] == "between"
    assert atoms[0]["negated"] is True


def test_number_value_null():
    atoms = parse_number_value("null")
    assert atoms[0]["op"] == "in"
    assert atoms[0]["values"] == [None]


def test_number_value_negated_null():
    atoms = parse_number_value("!null")
    assert atoms[0]["negated"] is True
    assert atoms[0]["values"] == [None]


def test_number_value_multi_with_null():
    atoms = parse_number_value("1|3|null")
    assert atoms[0]["op"] == "in"
    assert atoms[0]["values"] == [1, 3, None]


def test_number_value_mixed_ops():
    atoms = parse_number_value("!5|>10")
    assert len(atoms) == 2
    # both inherit the top-level ! negation
    assert atoms[0]["op"] == "in"
    assert atoms[0]["negated"] is True
    assert atoms[0]["values"] == [5]
    assert atoms[1]["op"] == "gt"
    assert atoms[1]["negated"] is True
    assert atoms[1]["value"] == 10


def test_number_value_invalid_empty():
    assert parse_number_value("") is None


# ── condition.md 判例表补遗（收官复核识别的组合形式缺口）───────────────


def test_number_value_negated_multi_merged():
    """判例：`!1|2|3` → 单 atom，! 作用于整个合并数组（非每值独立）。"""
    atoms = parse_number_value("!1|2|3")
    assert atoms == [{"op": "in", "negated": True, "values": [1, 2, 3]}]


def test_number_value_negated_multi_with_null():
    """判例：`!1|null` → 合并取反含 null。"""
    atoms = parse_number_value("!1|null")
    assert atoms == [{"op": "in", "negated": True, "values": [1, None]}]


def test_number_value_invalid_text():
    assert parse_number_value("abc") is None


def test_number_value_invalid_negate_only():
    assert parse_number_value("!") is None


# ── _parse_label_value ─────────────────────────────────────────────────


def test_label_value_simple():
    atoms = _parse_label_value("传说")
    assert atoms == [LabelAtom(negated=False, labels=["传说"])]


def test_label_value_negated():
    atoms = _parse_label_value("!传说")
    assert atoms == [LabelAtom(negated=True, labels=["传说"])]


def test_label_value_multi():
    atoms = _parse_label_value("火焰|冰霜")
    assert atoms == [LabelAtom(negated=False, labels=["火焰", "冰霜"])]


def test_label_value_negated_multi():
    atoms = _parse_label_value("!火焰|冰霜")
    assert atoms == [LabelAtom(negated=True, labels=["火焰", "冰霜"])]


def test_label_value_empty():
    assert _parse_label_value("") is None


def test_label_value_negate_only():
    assert _parse_label_value("!") is None


# ── _parse_string_value ────────────────────────────────────────────────


def test_string_value_substring():
    atoms = _parse_string_value("火球")
    assert atoms == [StringAtom(format="substring", negated=False, value="火球")]


def test_string_value_negated():
    atoms = _parse_string_value("!火球")
    assert atoms == [StringAtom(format="substring", negated=True, value="火球")]


def test_string_value_exact():
    atoms = _parse_string_value("=火球术")
    assert atoms == [StringAtom(format="exact", negated=False, value="火球术")]


def test_string_value_negated_exact():
    atoms = _parse_string_value("!=火球术")
    assert atoms == [StringAtom(format="exact", negated=True, value="火球术")]


def test_string_value_regex():
    atoms = _parse_string_value("/\\d+/")
    assert atoms == [StringAtom(format="regex", negated=False, value="\\d+")]


def test_string_value_negated_regex():
    atoms = _parse_string_value("!/[a-z]+/")
    assert atoms == [StringAtom(format="regex", negated=True, value="[a-z]+")]


def test_string_value_invalid_regex():
    assert _parse_string_value("/[") is None


def test_string_value_empty():
    assert _parse_string_value("") is None


# ── _parse_boolean_value ───────────────────────────────────────────────


def test_boolean_value_true():
    assert _parse_boolean_value("true") is True


def test_boolean_value_false():
    assert _parse_boolean_value("false") is False


def test_boolean_value_one():
    assert _parse_boolean_value("1") is True


def test_boolean_value_zero():
    assert _parse_boolean_value("0") is False


def test_boolean_value_case_insensitive():
    assert _parse_boolean_value("TRUE") is True
    assert _parse_boolean_value("False") is False


def test_boolean_value_invalid():
    assert _parse_boolean_value("abc") is None


def test_boolean_value_empty():
    assert _parse_boolean_value("") is None


# ── Hop syntax: [^]边->…->字段:值（本意模型复合左值，2026-08-25 收口）───


def test_forward_hop():
    groups, diag = parse([["英雄技能牌->费用：2"]])
    assert diag["applied"] == 1
    c = groups[0][0]
    assert c["type"] == "tag.number"
    assert c["tag_id"] == 48
    assert c["resolve"] == [{"tag_id": 380, "direction": "forward"}]


def test_backward_hop_caret():
    groups, diag = parse([["^英雄技能牌->费用：2"]])
    assert diag["applied"] == 1
    c = groups[0][0]
    assert c["type"] == "tag.number"
    assert c["tag_id"] == 48
    assert c["resolve"] == [{"tag_id": 380, "direction": "backward"}]


def test_backward_hop_caret_fullwidth():
    groups, diag = parse([["＾英雄技能牌->费用：2"]])
    assert diag["applied"] == 1
    assert groups[0][0]["resolve"] == [{"tag_id": 380, "direction": "backward"}]


def test_hop_chained_caret():
    groups, diag = parse([["^英雄技能牌->^升级技能牌->生命值：30"]])
    assert diag["applied"] == 1
    c = groups[0][0]
    assert c["type"] == "tag.number"
    assert c["tag_id"] == 45  # 生命值
    assert c["resolve"] == [
        {"tag_id": 380, "direction": "backward"},
        {"tag_id": 1086, "direction": "backward"},
    ]


def test_hop_chain_mixed_direction():
    groups, diag = parse([["英雄技能牌->^升级技能牌->生命值：30"]])
    assert diag["applied"] == 1
    assert groups[0][0]["resolve"] == [
        {"tag_id": 380, "direction": "forward"},
        {"tag_id": 1086, "direction": "backward"},
    ]


def test_hop_asset_terminal():
    groups, diag = parse([["英雄技能牌->名称：火球"]])
    assert diag["applied"] == 1
    c = groups[0][0]
    assert c["type"] == "card_asset.locale_string"
    assert c["db_column"] == "m_name"
    assert c["resolve"] == [{"tag_id": 380, "direction": "forward"}]


def test_hop_scope_terminal():
    groups, diag = parse([["英雄技能牌->职业：「法师 牧师」"]])
    assert diag["applied"] == 1
    # 「」值域展开 → 两个 OR group，各条件带同一条 resolve
    assert len(groups) == 2
    for g in groups:
        assert g[0]["resolve"] == [{"tag_id": 380, "direction": "forward"}]


def test_hop_fulltext_terminal_rejected():
    groups, diag = parse([["英雄技能牌->火球"]])
    assert diag["rejected"] == 1


def test_hop_bare_arrow_illegal():
    groups, diag = parse([["->费用：2"]])
    assert diag["rejected"] == 1


def test_hop_caret_only_edge_illegal():
    groups, diag = parse([["^->费用：2"]])
    assert diag["rejected"] == 1


def test_hop_unknown_tag():
    groups, diag = parse([["不存在标签->费用：2"]])
    assert diag["rejected"] == 1


def test_hop_edge_must_be_card_id():
    # 边必须是 card_id 型 tag；费用是 scalar 型
    groups, diag = parse([["费用->稀有度：传说"]])
    assert diag["rejected"] == 1


def test_hop_legacy_backarrow_rejected():
    # <- 镜像箭头已废弃（2026-08-25），不再按 hop 解析——降级为未知字段
    groups, diag = parse([["英雄技能牌<-费用：2"]])
    assert diag["rejected"] == 1


def test_hop_arrow_inside_quotes_ignored():
    # -> inside quotes is not parsed as hop
    groups, diag = parse([['"->"']])
    assert diag["applied"] == 1
    assert groups[0][0]["type"] == "fulltext"


def test_hop_arrow_inside_quotes_is_fulltext():
    # -> inside quotes is not parsed as hop
    groups, diag = parse([['"英雄技能牌->费用：2"']])
    assert diag["applied"] == 1
    assert groups[0][0]["type"] == "fulltext"
