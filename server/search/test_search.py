"""Smoke test for the search module — pure function TDD without PG."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.server.search.registry import Registry, FieldDef, build_registry
from src.server.search.parser import parse, parse_number_value, QueryAST, FieldNode, TextNode
from src.server.search.sql_builder import build_where, needs_join


def make_test_registry() -> Registry:
    """Build a minimal Registry for unit testing."""
    return Registry(
        tag_lookup={
            "费用": 48, "cost": 48, "COST": 48,
            "攻击力": 47, "atk": 47,
            "生命值": 45, "health": 45,
            "类型": 202, "card_type": 202,
            "职业": 199, "class": 199,
            "种族": 200, "race": 200,
            "稀有度": 203, "rarity": 203,
            "可收藏": 321, "collectible": 321,
            "法术派系": 1635, "spell_school": 1635,
            "多职业": 476,
            # Raw tag IDs
            "tag48": 48, "tag47": 47, "tag45": 45,
            "tag199": 199, "tag200": 200, "tag202": 202, "tag476": 476, "tag1440": 1440,
        },
        enum_labels={
            199: {"法师": 3, "牧师": 5, "战士": 7, "中立": 12, "圣骑士": 4},
            # tag476 bitfield shares class enum
            476: {"法师": 3, "牧师": 5, "圣骑士": 4, "战士": 7},
            202: {"法术": 5, "随从": 4, "英雄": 3, "武器": 7, "英雄技能": 10},
            200: {"野兽": 20, "龙": 21, "鱼人": 14, "野猪人": 93, "元素": 26},
            203: {"传说": 4, "史诗": 3, "稀有": 2, "普通": 1, "免费": 5},
        },
        race_tag_map={93: 1440},
        set_lookup={"酒馆战棋": 1453, "核心": 17, "经典": 3},
        set_standard_ids=[17, 1637],
        set_wild_ids=[3, 1453],
        card_fields={
            "m_name": FieldDef(name="m_name", type="string", source="card",
                               db_table="card_locale", db_column="name"),
            "名称": FieldDef(name="m_name", aliases=["名称", "name"], type="string", source="card",
                             db_table="card_locale", db_column="name"),
            "m_artistname": FieldDef(
                name="m_artistName",
                aliases=["艺术家", "artist"],
                type="string",
                source="card",
                db_table="card_raw", db_column="artist_name",
            ),
            "描述": FieldDef(name="描述", aliases=["text"], type="string", source="card_text",
                             db_table="card_text", db_column="plain_text"),
        },
        special_fields={
            "dbfid": FieldDef(
                name="dbfid", aliases=["dbf_id", "id"], type="number", source="special"
            ),
            "guid": FieldDef(name="guid", aliases=[], type="string", source="special"),
        },
        fields=[
            FieldDef(name="费用", aliases=["cost", "COST"], type="number", source="tag", tag_id=48),
            FieldDef(name="攻击力", aliases=["atk"], type="number", source="tag", tag_id=47),
            FieldDef(name="生命值", aliases=["health"], type="number", source="tag", tag_id=45),
            FieldDef(
                name="类型", aliases=["card_type"],
                type="enum", source="tag", tag_id=202,
                enum_values={"5": "法术", "4": "随从", "3": "英雄", "7": "武器"},
            ),
            FieldDef(name="职业", aliases=["class"], type="enum", source="tag", tag_id=199,
                     enum_values={"3": "法师", "5": "牧师", "12": "中立"},
                     synthetic={"primary": 199, "mode": "bitmask", "multi_tag": 476}),
            FieldDef(name="多职业", aliases=[], type="bitfield", source="tag", tag_id=476,
                     enum_values={"3": "法师", "5": "牧师", "4": "圣骑士",
                                  "6": "盗贼", "7": "战士", "8": "术士",
                                  "9": "萨满", "10": "猎人", "11": "德鲁伊",
                                  "13": "恶魔猎手", "14": "死亡骑士"}),
            FieldDef(name="种族", aliases=["race"], type="enum", source="tag", tag_id=200,
                     enum_values={"14": "鱼人", "20": "野兽", "21": "龙", "93": "野猪人", "26": "元素"},
                     synthetic={"primary": 200, "mode": "bool_tags", "race_tags": {93: 1440}}),
            FieldDef(name="可收藏", aliases=["collectible"], type="boolean", source="tag", tag_id=321),
            FieldDef(name="m_name", aliases=["名称", "name"], type="string", source="card",
                     db_table="card_locale", db_column="name"),
            FieldDef(name="描述", aliases=["text"], type="string", source="card_text",
                     db_table="card_text", db_column="plain_text"),
            FieldDef(name="set_id", aliases=[], type="number", source="set"),
            FieldDef(name="系列", aliases=["set", "cardset"], type="enum", source="set",
                     enum_values={"17": "核心", "3": "经典"}),
            FieldDef(name="is_standard", aliases=[], type="boolean", source="set"),
            FieldDef(name="dbfid", aliases=["dbf_id", "id"], type="number", source="special"),
            FieldDef(name="guid", aliases=[], type="string", source="card"),
            # Raw tag entries — skip enum/synthetic, direct numeric access
            FieldDef(name="tag48", aliases=[], type="number", source="tag_raw", tag_id=48),
            FieldDef(name="tag47", aliases=[], type="number", source="tag_raw", tag_id=47),
            FieldDef(name="tag199", aliases=[], type="number", source="tag_raw", tag_id=199),
            FieldDef(name="tag200", aliases=[], type="number", source="tag_raw", tag_id=200),
            FieldDef(name="tag476", aliases=[], type="number", source="tag_raw", tag_id=476),
            FieldDef(name="tag1440", aliases=[], type="number", source="tag_raw", tag_id=1440),
        ],
    )


REG = make_test_registry()


# ── 1. Tokenizer + Parser smoke tests ────────────────────────────────────────


def test_empty():
    ast = parse("", REG)
    assert len(ast.or_groups) == 0


def test_fulltext():
    ast = parse("火球", REG)
    assert len(ast.or_groups) == 1
    assert len(ast.or_groups[0]) == 1
    assert isinstance(ast.or_groups[0][0], TextNode)
    assert ast.or_groups[0][0].value == "火球"


def test_simple_tag():
    ast = parse("费用:5", REG)
    assert len(ast.or_groups) == 1
    node = ast.or_groups[0][0]
    assert isinstance(node, FieldNode)
    assert node.field == "费用"
    assert node.tag_id == 48
    assert node.value == "5"


def test_or_groups():
    ast = parse("火球 寒冰", REG)
    assert len(ast.or_groups) == 2


def test_and_within_or():
    ast = parse("火球&类型:法术 寒冰", REG)
    assert len(ast.or_groups) == 2
    assert len(ast.or_groups[0]) == 2  # 火球 AND 类型:法术


def test_negation():
    ast = parse("类型:!法术", REG)
    node = ast.or_groups[0][0]
    assert isinstance(node, FieldNode)
    assert node.negated is True


def test_scope():
    ast = parse("职业:「法师 牧师」", REG)
    assert len(ast.or_groups) == 1
    node = ast.or_groups[0][0]
    from src.server.search.parser import ScopeNode
    assert isinstance(node, ScopeNode)
    assert len(node.or_groups) == 2  # 法师 OR 牧师


def test_scope_and():
    ast = parse("职业:「法师&!牧师」", REG)
    node = ast.or_groups[0][0]
    from src.server.search.parser import ScopeNode
    assert isinstance(node, ScopeNode)
    assert len(node.or_groups) == 1  # single AND group
    assert len(node.or_groups[0]) == 2  # 法师 AND !牧师


def test_pure_number():
    ast = parse("12345", REG)
    node = ast.or_groups[0][0]
    assert isinstance(node, TextNode)
    assert node.value == "12345"


def test_number_value_parsing():
    assert parse_number_value("3") == ("compound", {"conditions": [("eq", 3, None)], "nullable": False, "op_prefix": ""})
    assert parse_number_value(">5")[0] == "compound"
    assert parse_number_value("1-3")[0] == "compound"
    assert parse_number_value("0|3|7")[0] == "compound"
    assert parse_number_value("null") == ("is_null", {})
    assert parse_number_value("0?")[1]["nullable"] is True
    assert parse_number_value("abc") is None


# ── 2. SQL builder smoke tests ───────────────────────────────────────────────


def test_sql_number():
    ast = parse("费用:5", REG)
    sql, params = build_where(ast, REG)
    assert "tag_id = 48" in sql
    assert params == {"tag_1": 5}


def test_sql_number_range():
    ast = parse("费用:1-3", REG)
    sql, params = build_where(ast, REG)
    assert ">=" in sql
    assert "<=" in sql


def test_sql_enum():
    ast = parse("类型:法术", REG)
    sql, params = build_where(ast, REG)
    assert "tag_id = 202" in sql
    assert params["enum_1"] == 5  # 法术 = 5


def test_sql_boolean():
    ast = parse("可收藏:true", REG)
    sql, params = build_where(ast, REG)
    assert "tag_id = 321" in sql
    assert params["bool_1"] == 1


def test_sql_null():
    ast = parse("费用:null", REG)
    sql, params = build_where(ast, REG)
    assert "NOT EXISTS" in sql


def test_sql_nullable():
    ast = parse("费用:0?", REG)
    sql, params = build_where(ast, REG)
    assert "NOT EXISTS" in sql


def test_sql_fulltext():
    ast = parse("火球", REG)
    sql, params = build_where(ast, REG)
    assert "cl_zh.name ILIKE" in sql
    assert "ct_zh.plain_text ILIKE" in sql
    assert "cr.guid ILIKE" in sql
    assert params["ft_1"] == "%火球%"


def test_sql_fulltext_pure_number():
    ast = parse("12345", REG)
    sql, params = build_where(ast, REG)
    assert "cr.dbf_id" in sql


def test_sql_set():
    ast = parse("set_id:17", REG)
    sql, params = build_where(ast, REG)
    assert "cr.set_id" in sql


def test_sql_dbfid():
    ast = parse("dbfid:12345", REG)
    sql, params = build_where(ast, REG)
    assert "cr.dbf_id" in sql
    assert params["dbf_1"] == 12345


def test_sql_guid():
    ast = parse("guid:GIL_123", REG)
    sql, params = build_where(ast, REG)
    assert "cr.guid ILIKE" in sql


# ── 3. JOIN detection ────────────────────────────────────────────────────────


def test_join_detection_fulltext():
    jn = needs_join(parse("火球", REG), REG)
    assert jn["card_locale"] is True
    assert jn["card_text"] is True
    assert jn["card_tag"] is False


def test_join_detection_tag():
    jn = needs_join(parse("费用:>5", REG), REG)
    assert jn["card_tag"] is True
    assert jn["card_locale"] is False
    assert jn["card_text"] is False


def test_join_detection_set_only():
    jn = needs_join(parse("set_id:17&dbfid:12345", REG), REG)
    assert jn["card_tag"] is False
    assert jn["card_locale"] is False
    assert jn["card_text"] is False


# ── 4. Error handling & edge cases ────────────────────────────────────────────


def test_unclosed_scope():
    """「 without 」— warn + discard unit, leftover prefix falls to text."""
    ast = parse("职业:「法师", REG)
    assert len(ast.warnings) >= 1
    assert any("未闭合" in w.message for w in ast.warnings)
    # Scope discarded; 职业: without scope falls back as text
    assert len(ast.or_groups) >= 1


def test_unclosed_quote_ascii():
    """Unclosed ASCII double quote."""
    ast = parse('描述:"战吼', REG)
    # Tokenizer eats the rest of the string, parser sees it as text
    # Should not crash
    assert ast is not None


def test_unclosed_quote_fullwidth():
    """Unclosed full-width double quote."""
    ast = parse("描述:\u201c战吼", REG)
    assert ast is not None


def test_isolated_ampersand():
    """& at start or with nothing after."""
    ast = parse("&火球", REG)
    assert len(ast.warnings) >= 1
    assert "孤立的 &" in ast.warnings[0].message


def test_ampersand_at_end():
    ast = parse("火球&", REG)
    assert len(ast.warnings) >= 1


def test_not_without_value():
    """!: after colon but no value → field has no effect, no crash."""
    ast = parse("费用:!", REG)
    # Should return empty FieldNode (no value) — sql_builder skips it
    sql, params = build_where(ast, REG)
    assert sql == "TRUE"


def test_empty_field_value():
    """field: without value → no-op."""
    ast = parse("费用:", REG)
    sql, params = build_where(ast, REG)
    assert sql == "TRUE"


def test_unknown_field_fallback_to_fulltext():
    """Unknown field name → whole thing becomes full-text, not error."""
    ast = parse("抉择:造成伤害", REG)
    # "抉择" not in REG → should fall back to full-text
    assert len(ast.or_groups) == 1
    node = ast.or_groups[0][0]
    from src.server.search.parser import TextNode
    assert isinstance(node, TextNode)
    assert "抉择" in node.value


def test_operator_without_number():
    ast = parse("费用:>", REG)
    # parse_number_value returns None → field has no effect
    sql, params = build_where(ast, REG)
    assert sql == "TRUE"


def test_invalid_regex():
    """Unclosed regex → should not crash."""
    ast = parse("描述:/[unclosed/", REG)
    # Parser doesn't validate regex; sql_builder catches re.error
    sql, params = build_where(ast, REG)
    # Should not contain regex ~ operator (caught by re.error)
    assert "~" not in sql


def test_multiple_spaces():
    ast = parse("火球    寒冰", REG)
    assert len(ast.or_groups) == 2


def test_quoted_value_with_ampersand():
    """& inside quotes is literal, not AND."""
    ast = parse('描述:"foo & bar"', REG)
    # tokenizer strips quotes, parser sees the value with & as text
    assert len(ast.or_groups) == 1
    assert len(ast.or_groups[0]) == 1
    node = ast.or_groups[0][0]
    assert isinstance(node, FieldNode)
    assert "&" in node.value


def test_backslash_escape_ampersand():
    """\\& makes & literal."""
    ast = parse("5\\&3", REG)
    node = ast.or_groups[0][0]
    from src.server.search.parser import TextNode
    assert isinstance(node, TextNode)
    assert "\\&" in node.value or "&" in node.value


def test_scope_inside_scope():
    """Nested 「」 — outer scope distributes to inner scope node, no crash."""
    ast = parse("职业:「类型:「法术 随从」」", REG)
    assert ast is not None


def test_exclamation_in_fulltext():
    """! in plain text is NOT full-text negation."""
    ast = parse("!火球", REG)
    node = ast.or_groups[0][0]
    from src.server.search.parser import TextNode
    assert isinstance(node, TextNode)
    assert "!" in node.value


def test_fullwidth_colon():
    ast = parse("费用：3", REG)
    node = ast.or_groups[0][0]
    assert isinstance(node, FieldNode)
    assert node.tag_id == 48


def test_fullwidth_not():
    ast = parse("类型：！法术", REG)
    node = ast.or_groups[0][0]
    assert node.negated is True


def test_not_boolean():
    ast = parse("可收藏:!true", REG)
    assert ast.or_groups[0][0].negated is True


def test_boolean_false():
    """可收藏:false → tag_value = 0."""
    ast = parse("可收藏:false", REG)
    sql, params = build_where(ast, REG)
    assert "tag_id = 321" in sql
    assert params["bool_1"] == 0


def test_boolean_not_false():
    """可收藏:!false → NOT (tag_value = 0)."""
    ast = parse("可收藏:!false", REG)
    sql, params = build_where(ast, REG)
    assert "NOT" in sql
    assert "tag_id = 321" in sql
    assert params["bool_1"] == 0


def test_boolean_ge1_kind():
    """bool_kind=ge1 → true means >= 1, not = 1."""
    from src.server.search.registry import FieldDef, Registry
    reg = Registry(
        tag_lookup={"可收藏": 321, "collectible": 321},
        enum_labels={},
        race_tag_map={},
        set_lookup={},
        set_standard_ids=[],
        set_wild_ids=[],
        card_fields={},
        special_fields={},
        fields=[FieldDef(name="可收藏", aliases=["collectible"], type="boolean",
                         source="tag", tag_id=321, bool_kind="ge1")],
    )
    ast = parse("可收藏:true", reg)
    sql, params = build_where(ast, reg)
    assert ">=" in sql
    assert params["bool_1"] == 1


def test_enum_substring_match():
    """Enum value with substring match on label."""
    ast = parse("稀有度:传", REG)
    node = ast.or_groups[0][0]
    assert node.value == "传"  # raw value kept, sql_builder resolves


def test_set_name_lookup():
    ast = parse("系列:核心", REG)
    sql, params = build_where(ast, REG)
    assert "cr.set_id" in sql
    assert params["set_1"] == 17


def test_field_value_contains_fullwidth_colon():
    """描述:战吼： — value="战吼"，尾随 ： 触发 warning（应写成 描述:"战吼："）."""
    ast = parse("描述:战吼：", REG)
    node = ast.or_groups[0][0]
    assert isinstance(node, FieldNode)
    assert node.value == "战吼"
    assert len(ast.warnings) >= 1
    assert any("：" in w.message for w in ast.warnings)


def test_synthetic_class_bitmask():
    """职业:法师 → EXISTS(tag199=3) OR EXISTS(tag476 bit 2)"""
    ast = parse("职业:法师", REG)
    sql, params = build_where(ast, REG)
    assert "tag_id = 199" in sql
    assert "tag_id = 476" in sql


def test_synthetic_class_not_bitmask():
    """职业:!法师 → NOT of the expanded expression."""
    ast = parse("职业:!法师", REG)
    sql, params = build_where(ast, REG)
    assert "NOT" in sql
    assert "tag_id = 199" in sql
    assert "tag_id = 476" in sql


def test_synthetic_class_neutral_excludes_multiclass():
    """职业:中立 — tag199=12 AND 无多职业 bitmask 才命中."""
    ast = parse("职业:中立", REG)
    sql, params = build_where(ast, REG)
    assert "tag_id = 199" in sql
    assert "tag_id = 476" in sql
    # Must have the neutral exclusion: NOT EXISTS(tag476 > 0)
    assert "tag_value > 0" in sql


def test_synthetic_class_not_neutral():
    """职业:!中立 — NOT of the expanded neutral expression."""
    ast = parse("职业:!中立", REG)
    sql, params = build_where(ast, REG)
    assert "NOT" in sql
    assert "tag_id = 199" in sql


def test_synthetic_race_bool_tags():
    """种族:野猪人 → EXISTS(tag200=93) OR EXISTS(tag1440=1)."""
    ast = parse("种族:野猪人", REG)
    sql, params = build_where(ast, REG)
    assert "tag_id = 200" in sql
    assert "tag_id = 1440" in sql


def test_bare_scope_without_field():
    """「测」试 — 「前无字段名 → 全部 warn 掉，无可用条件."""
    ast = parse("「测」试", REG)
    assert len(ast.warnings) >= 1
    assert len(ast.or_groups) == 0
    # 「」是纯语法字符，无前置字段名就是非法，不降级为全文搜索


def test_scope_with_trailing_text():
    """类型:「测」试 — 「测」→ 类型:测（enum无匹配→FALSE），试→trailing garbage."""
    ast = parse("类型:「测」试", REG)
    assert len(ast.or_groups) >= 1
    from src.server.search.parser import ScopeNode
    assert isinstance(ast.or_groups[0][0], ScopeNode)
    assert any("试" in w.message for w in ast.warnings)


def test_scope_number_with_nullable():
    """生命值:「5|3|100?|0?」 — scope分发，任意? → 整体加NOT EXISTS."""
    ast = parse("生命值:「5|3|100?|0?」", REG)
    sql, params = build_where(ast, REG)
    assert "tag_id = 45" in sql
    # nullable: any ? → whole expression OR NOT EXISTS
    assert "NOT EXISTS" in sql


def test_card_text_with_question_mark():
    """描述:100? — 字符串字段，? 不特殊，字面 ILIKE %100?%."""
    ast = parse("描述:100?", REG)
    sql, params = build_where(ast, REG)
    assert "plain_text ILIKE" in sql
    assert params["ct_1"] == "%100?%"
    assert "NOT EXISTS" not in sql


# ── 5. Raw tag access ────────────────────────────────────────────────────────


def test_raw_tag_numeric():
    """tag199:3 — 裸数值比较，不走枚举翻译，不触发合成."""
    ast = parse("tag199:3", REG)
    sql, params = build_where(ast, REG)
    assert "tag_id = 199" in sql
    assert "tag_value" in sql
    # No synthetic expansion (no tag 476)
    assert "tag_id = 476" not in sql
    # No enum label → value translation
    assert params["tag_1"] == 3


def test_raw_tag_not_trigger_synthetic():
    """tag199:3 不会像 职业:法师 那样展开 tag476."""
    ast_class = parse("职业:法师", REG)
    sql_class, _ = build_where(ast_class, REG)
    assert "tag_id = 476" in sql_class  # synthetic fires

    ast_raw = parse("tag199:3", REG)
    sql_raw, _ = build_where(ast_raw, REG)
    assert "tag_id = 476" not in sql_raw  # raw skips it


# ── 6. Bitfield ──────────────────────────────────────────────────────────────


def test_bitfield_single():
    """多职业:法师 → EXISTS(tag476, ((value >> 2) & 1) = 1)."""
    ast = parse("多职业:法师", REG)
    sql, params = build_where(ast, REG)
    assert "tag_id = 476" in sql
    assert ">> 2" in sql
    assert "& 1" in sql


def test_bitfield_scope_and():
    """多职业:「法师 牧师」 → bit 2 AND bit 4."""
    ast = parse("多职业:「法师 牧师」", REG)
    sql, params = build_where(ast, REG)
    assert "tag_id = 476" in sql
    assert ">> 2" in sql  # 法师
    assert ">> 4" in sql  # 牧师
    assert " AND " in sql  # both bits must be set


def test_bitfield_negation():
    """多职业:!法师 → NOT EXISTS(tag476, bit 2)."""
    ast = parse("多职业:!法师", REG)
    sql, params = build_where(ast, REG)
    assert "NOT" in sql
    assert "tag_id = 476" in sql


def test_bitfield_vs_synthetic():
    """多职业:法师 只查 tag476 bitmask, 职业:法师 还加 EXISTS(tag199)."""
    bit_sql, _ = build_where(parse("多职业:法师", REG), REG)
    syn_sql, _ = build_where(parse("职业:法师", REG), REG)
    assert "tag_id = 199" in syn_sql     # 职业 includes tag199
    assert "tag_id = 199" not in bit_sql  # 多职业 does NOT


def test_race_primary():
    """种族:野兽 → tag200=20，不存在时也走 EXISTS（牌库等效不需要 OR）. Actually just EXISTS tag200."""
    sql, _ = build_where(parse("种族:野兽", REG), REG)
    assert "tag_id = 200" in sql


def test_race_secondary():
    """种族:野猪人 → tag200=93 OR tag1440=1（bool_tags 二次展开）."""
    sql, _ = build_where(parse("种族:野猪人", REG), REG)
    assert "tag_id = 200" in sql
    assert "tag_id = 1440" in sql


def test_race_raw_secondary_tag():
    """tag1440:1 → 裸查 isRaceTag，不牵动 tag200."""
    sql, _ = build_where(parse("tag1440:1", REG), REG)
    assert "tag_id = 1440" in sql
    assert "tag_id = 200" not in sql


def test_quoted_value_with_fullwidth_colon():
    """描述:"战吼：" — quoted, colon is literal text inside value."""
    ast = parse("描述:\u201c战吼：\u201d", REG)
    node = ast.or_groups[0][0]
    assert isinstance(node, FieldNode)
    assert "：" in node.value


