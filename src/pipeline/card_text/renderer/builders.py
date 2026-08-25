"""CardTextBuilder 实现 —— 每个 build_xxx 函数对应一个 C# CardTextBuilderType。

CardTextBuilderType 枚举来源: Assembly-CSharp/Assets/Card.cs

公共管线 (common_pipeline) 在 common.py 中定义，所有 builder 最终都经过它。
"""

import re
from collections.abc import Callable

from .common import common_pipeline
from .game_strings import get_gs
from .minion_type_ref import MINION_TYPE_REF
from .bonus_effects import BONUS_EFFECTS


# ═══════════════════════════════════════════════════════════════════════════════
# 共享辅助函数
# ═══════════════════════════════════════════════════════════════════════════════

def _get_tag(tags: dict, tag_id: str | int, default: int = 0) -> int:
    """安全获取 tag 整数值，自动处理 str→int 转换。"""
    val = tags.get(str(tag_id), default)
    if isinstance(val, str):
        val = int(val)
    return val


def _truncate_before_at(text: str) -> str:
    """截取第一个 @ 之前的文本。无 @ 时返回全文。"""
    idx = text.find("@")
    return text[:idx] if idx >= 0 else text


def _truncate_after_at(text: str) -> str:
    """截取第一个 @ 之后的文本。无 @ 时返回全文。"""
    idx = text.find("@")
    return text[idx + 1:] if idx >= 0 else text


def _select_at_segment(text: str, index: int) -> str:
    """按 @ 分割后取第 index 段。越界时返回全文。

    对齐 HiddenChoiceCardTextBuilder.GetCorrectSubstring 的越界族（type 16）；
    MultiAltText 家族（28/33）越界是 Mathf.Clamp 夹到最近段，用
    _select_at_segment_clamped——两族语义不同，勿合并。"""
    parts = text.split("@")
    return parts[index] if index < len(parts) else text


def _select_at_segment_clamped(text: str, index: int) -> str:
    """按 @ 分割后取第 index 段，越界夹到最近合法段。

    对齐 MultiAltText 家族 GetAlternateTextSubstring 的 Mathf.Clamp(0, len-1)：
    负索引夹回段 0，超上限夹到最后一段（C# 打 warning 后取最近段）。"""
    parts = text.split("@")
    return parts[max(0, min(index, len(parts) - 1))]


def _skip_at_segments(text: str, count: int) -> str:
    """跳过前 count 个 @ 分段，返回剩余文本（到下一个 @ 为止）。"""
    idx = text.find("@")
    if idx < 0:
        return text
    for _ in range(count):
        text = text[idx + 1:]
        idx = text.find("@")
        if idx < 0:
            return text
    return text[:idx] if idx >= 0 else text


def _unknown_placeholder(locale: str) -> str:
    """GAMEPLAY_UNKNOWN_CREATED_BY 裸真值（游戏表三 locale 实测均无「」；
    「」由 _fill_unknown 统一恰好加一层——有则不重复，用户裁决 2026-08-22）。"""
    return get_gs(locale, "GAMEPLAY_UNKNOWN_CREATED_BY", "another card")


def _fill_unknown(text: str, slot: str, locale: str) -> str:
    """slot → 「占位符」，括号恰好一层：jaJP 等模板自带「{0}」（含夹 <b> 等标签的
    「<b>{0}</b>」变体）时不重复包裹。"""
    text = text.replace(slot, f"「{_unknown_placeholder(locale)}」")
    # 去一层重复括号；标签组可为空，覆盖 「「X」」 与 「<b>「X」</b>」 两型
    return re.sub(
        r"「((?:<[^>]+>)*)「(.+?)」((?:</[^>]+>)*)」",
        lambda m: f"「{m.group(1)}{m.group(2)}{m.group(3)}」",
        text,
    )


# ═══════════════════════════════════════════════════════════════════════════════
# DEFAULT & 无操作型（基类路径，仅走 common_pipeline）
# ═══════════════════════════════════════════════════════════════════════════════

def build_default(card_data: dict, locale: str = "zhCN") -> str:
    """DEFAULT (type=0)。对应 C# CardTextBuilder.BuildCardTextInHand。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    return common_pipeline(raw)


def build_modular_entity(card_data: dict, locale: str = "zhCN") -> str:
    """ModularEntityCardTextBuilder (type=3)。静态卡查无文本（需运行时组装模块）。"""
    return ""


# ═══════════════════════════════════════════════════════════════════════════════
# @ 文本分隔符型 —— 取 @ 之前/之后
# ═══════════════════════════════════════════════════════════════════════════════

def build_jade_golem(card_data: dict, locale: str = "zhCN") -> str:
    """JadeGolemCardTextBuilder (type=1/2)。取 @ 之后的静态文本（手牌版本）。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = common_pipeline(raw)
    return _truncate_after_at(text)


def build_kazakus_potion(card_data: dict, locale: str = "zhCN") -> str:
    """KazakusPotionEffectCardTextBuilder (type=4)。取 @ 之前的详细文本。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = common_pipeline(raw)
    return _truncate_before_at(text)


def build_primordial_wand(card_data: dict, locale: str = "zhCN") -> str:
    """PrimordialWandCardTextBuilder (type=5)。取 @ 之前的静态描述文本。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = common_pipeline(raw)
    return _truncate_before_at(text)


def build_player_tag_threshold(card_data: dict, locale: str = "zhCN") -> str:
    """PlayerTagThresholdCardTextBuilder (type=10/11)。仅保留 @ 之前的前缀文本。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = common_pipeline(raw)
    return _truncate_before_at(text)


def build_hidden_entity(card_data: dict, locale: str = "zhCN") -> str:
    """HiddenEntityCardTextBuilder (type=24)。取 @ 前段。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = _truncate_before_at(raw)
    return common_pipeline(text)


def build_reference_sdn1_entity_power(card_data: dict, locale: str = "zhCN") -> str:
    """ReferenceScriptDataNum1EntityPower (type=29)。截断 @ 之前文本。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = common_pipeline(raw)
    return _truncate_before_at(text)


def build_spell_absorb(card_data: dict, locale: str = "zhCN") -> str:
    """SpellAbsorbCardTextBuilder (type=37)。截取 @ 之前文本。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = common_pipeline(raw)
    return _truncate_before_at(text)


def build_reference_sdn1_class(card_data: dict, locale: str = "zhCN") -> str:
    """ReferenceScriptDataNum1Class (type=42)。@ 分段取前段。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = _truncate_before_at(raw)
    return common_pipeline(text)


# ═══════════════════════════════════════════════════════════════════════════════
# @ 分段选择型 —— 按 tag 选择 @ 分隔的某一段
# ═══════════════════════════════════════════════════════════════════════════════

def build_alternate_card_text(card_data: dict, locale: str = "zhCN") -> str:
    """AlternateCardTextCardTextBuilder (type=6)。@ 分隔多版本，按 tag 955 选择。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = common_pipeline(raw)
    tags = card_data.get("tags", {})
    alt_idx = _get_tag(tags, 955)  # USE_ALTERNATE_CARD_TEXT
    return _skip_at_segments(text, alt_idx)


def build_hidden_choice(card_data: dict, locale: str = "zhCN") -> str:
    """HiddenChoiceCardTextBuilder (type=16)。@ 分隔多选项，按 tag 选择。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})

    # HIDDEN_CHOICE_OVERRIDE = 2946, HIDDEN_CHOICE = 813
    # 注意：0 是合法值（选第一段），不能用 or 短路
    choice = _get_tag(tags, 2946)
    if choice == 0 and str(2946) not in tags:
        choice = _get_tag(tags, 813)

    text = _select_at_segment(raw, choice)
    return common_pipeline(text)


def build_alt_text_sdn1_sdn2_entity_power(card_data: dict, locale: str = "zhCN") -> str:
    """AltTextScriptDataNum1Num2EntityPowerCardTextBuilder (type=38)。按 tag 955 选 @ 分段。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})
    text = common_pipeline(raw)
    alt_idx = _get_tag(tags, 955)  # USE_ALTERNATE_CARD_TEXT
    return _skip_at_segments(text, alt_idx)


# ═══════════════════════════════════════════════════════════════════════════════
# @ 值替换型 —— @ 替换为 tag 数值或 game_strings
# ═══════════════════════════════════════════════════════════════════════════════

def build_script_data_num1(card_data: dict, locale: str = "zhCN") -> str:
    """ScriptDataNum1CardTextBuilder (type=7)。@ 是 TAG_SCRIPT_DATA_NUM_1 (tag 2) 占位符。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})
    tag_val = _get_tag(tags, 2)

    # 找到所有 @ 的位置
    at_positions = [m.start() for m in re.finditer("@", raw)]

    if len(at_positions) == 2 and tag_val == 0:
        # 特殊处理：2 个 @ 且 tag=0 → 只取第一个 @ 之前的文本
        text = raw[:at_positions[0]]
    else:
        text = raw.replace("@", str(tag_val))

    return common_pipeline(text)


def build_galakrond_counter(card_data: dict, locale: str = "zhCN") -> str:
    """GalakrondCounterCardTextBuilder (type=8)。@ 替换为 GALAKROND_TWICE。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    value = get_gs(locale, "GALAKROND_TWICE", "GALAKROND_TWICE")
    text = raw.replace("@", value)
    return common_pipeline(text)


def build_score_value_count_down(card_data: dict, locale: str = "zhCN") -> str:
    """ScoreValueCountDownCardTextBuilder (type=25)。@ → SCORE_VALUE_1 (tag 451)。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})
    val = _get_tag(tags, 451)
    text = raw.replace("@", str(val))
    return common_pipeline(text)


def build_reference_sdn_card_race(card_data: dict, locale: str = "zhCN") -> str:
    """ReferenceScriptDataNumCardRaceCardTextBuilder (type=31)。

    @ → QUEST_PROGRESS_TOTAL；{0}..{5} → 随从类型（TAG_SCRIPT_DATA_NUM_1..6，36.2.2 起 6 槽）。
    C# 36.2.2 将 BuildFormatedText 从 2 槽泛化为 6 槽（数组循环，值为 0 的槽产出空串）。
    本移植沿用既有约定：出现的 {N} 占位符替换为 locale 对应的随从类型说法。
    """
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})

    count = _get_tag(tags, 535)  # QUEST_PROGRESS_TOTAL
    text = raw.replace("@", str(count))

    ref = MINION_TYPE_REF.get(locale, MINION_TYPE_REF["enUS"])
    for n in range(6):
        placeholder = "{" + str(n) + "}"
        if placeholder in text:
            text = text.replace(placeholder, ref)

    return common_pipeline(text)


def build_battlegrounds_zilliax(card_data: dict, locale: str = "zhCN") -> str:
    """BattlegroundsZilliaxCardTextBuilder (type=36)。@ → {额外效果}。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    ref = BONUS_EFFECTS.get(locale, BONUS_EFFECTS["enUS"])
    text = raw.replace("@", ref)
    return common_pipeline(text)


# ═══════════════════════════════════════════════════════════════════════════════
# {N} 占位符替换型
# ═══════════════════════════════════════════════════════════════════════════════

def build_decorate(card_data: dict, locale: str = "zhCN") -> str:
    """DecorateCardTextBuilder (type=9)。{0}→COST, {1}→TAG_SCRIPT_DATA_NUM_2。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})
    cost = _get_tag(tags, 48)  # COST
    prog = _get_tag(tags, 3)   # TAG_SCRIPT_DATA_NUM_2
    text = raw.replace("{0}", str(cost)).replace("{1}", str(prog))
    return common_pipeline(text)


def build_script_data_num1_num2(card_data: dict, locale: str = "zhCN") -> str:
    """ScriptDataNum1Num2CardTextBuilder (type=26)。{0}→SDN1, {1}→SDN2。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})
    tag1 = _get_tag(tags, 2)
    tag2 = _get_tag(tags, 3)
    text = raw.replace("{0}", str(tag1)).replace("{1}", str(tag2))
    return common_pipeline(text)


def build_multi_alt_text_script_data_nums(card_data: dict, locale: str = "zhCN") -> str:
    """MultiAltTextScriptDataNumsCardTextBuilder (type=28)。{0}~{5}→SDN1~6，再按 @ 分段选择。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})

    text = raw
    for i, tag_id in enumerate([2, 3, 2889, 2919, 2920, 2921]):
        text = text.replace(f"{{{i}}}", str(_get_tag(tags, tag_id)))

    alt_idx = _get_tag(tags, 955)  # USE_ALTERNATE_CARD_TEXT
    text = _select_at_segment_clamped(text, alt_idx)
    return common_pipeline(text)


def build_multi_alt_text_sdn6_card_dbid(card_data: dict, locale: str = "zhCN") -> str:
    """MultiAltTextScriptDataNums_Ref_SDN6_CardDBID (type=33)。与 type 28 同，但 SDN6→CardDBID 占位。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})

    text = raw
    for i, tag_id in enumerate([2, 3, 2889, 2919, 2920, 2921]):
        if tag_id == 2921:  # TAG_SCRIPT_DATA_NUM_6 → CardDBID，静态不可解析
            text = _fill_unknown(text, f"{{{i}}}", locale)
        else:
            text = text.replace(f"{{{i}}}", str(_get_tag(tags, tag_id)))

    alt_idx = _get_tag(tags, 955)  # USE_ALTERNATE_CARD_TEXT
    text = _select_at_segment_clamped(text, alt_idx)
    return common_pipeline(text)


def build_battlegrounds_tavern_spell(card_data: dict, locale: str = "zhCN") -> str:
    """BattlegroundsTavernSpellCardTextBuilder (type=40)。@ 分段取 index 0, {0}~{3}→SDN1~4。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})

    text = raw.split("@")[0]
    for i, tag_id in enumerate([2, 3, 2889, 2919]):
        text = text.replace(f"{{{i}}}", str(_get_tag(tags, tag_id)))

    return common_pipeline(text)


def build_dynamic_keyword(card_data: dict, locale: str = "zhCN") -> str:
    """DynamicKeywordCardTextBuilder (type=41)。{0}{1} → {额外效果}。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    ref = BONUS_EFFECTS.get(locale, BONUS_EFFECTS["enUS"])
    text = raw.replace("{0}", ref).replace("{1}", ref)
    return common_pipeline(text)


def build_battlegrounds_deep_blues(card_data: dict, locale: str = "zhCN") -> str:
    """BattlegroundsDeepBluesCardTextBuilder (type=45)。{0}{1} → SDN1/SDN2。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})
    sdn1 = _get_tag(tags, 2)
    sdn2 = _get_tag(tags, 3)
    text = raw.replace("{0}", str(sdn1)).replace("{1}", str(sdn2))
    return common_pipeline(text)


# ═══════════════════════════════════════════════════════════════════════════════
# 实体名占位符型 —— {N} → GAMEPLAY_UNKNOWN_CREATED_BY
# ═══════════════════════════════════════════════════════════════════════════════

def build_multiple_entity_names(card_data: dict, locale: str = "zhCN") -> str:
    """MultipleEntityNamesCardTextBuilder (type=12)。{0}..{9} → unknown（静态无 GameState）。"""
    raw = card_data["CARD"]["m_textInHand"][locale]

    text = raw
    for i in range(10):
        text = _fill_unknown(text, f"{{{i}}}", locale)

    return common_pipeline(text)


def build_zombeast_enchantment(card_data: dict, locale: str = "zhCN") -> str:
    """ZombeastEnchantmentCardTextBuilder (type=15)。{0}{1} → unknown。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = _fill_unknown(_fill_unknown(raw, "{0}", locale), "{1}", locale)
    return common_pipeline(text)


def build_reference_creator_entity(card_data: dict, locale: str = "zhCN") -> str:
    """ReferenceCreatorEntityCardTextBuilder (type=18)。{0} → unknown。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = _fill_unknown(raw, "{0}", locale)
    return common_pipeline(text)


def build_reference_script_data_num1_entity(card_data: dict, locale: str = "zhCN") -> str:
    """ReferenceScriptDataNum1EntityCardTextBuilder (type=19)。@→SDN2, {0}→unknown。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})

    text = raw
    if "@" in text:
        tag2 = _get_tag(tags, 3)
        text = text.replace("@", str(tag2))

    text = _fill_unknown(text, "{0}", locale)
    return common_pipeline(text)


def build_reference_script_data_num1_num2_entity(card_data: dict, locale: str = "zhCN") -> str:
    """ReferenceScriptDataNum1Num2EntityCardTextBuilder (type=20/23)。{0}{1} → unknown。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = _fill_unknown(_fill_unknown(raw, "{0}", locale), "{1}", locale)
    return common_pipeline(text)


def build_reference_sdn1_card_dbid(card_data: dict, locale: str = "zhCN") -> str:
    """ReferenceScriptDataNum1CardDBIDCardTextBuilder (type=30)。{0} → unknown。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = _fill_unknown(raw, "{0}", locale)
    return common_pipeline(text)


# ═══════════════════════════════════════════════════════════════════════════════
# 特殊逻辑型
# ═══════════════════════════════════════════════════════════════════════════════

def build_gameplay_string(card_data: dict, locale: str = "zhCN") -> str:
    """GameplayStringTextBuilder (type=13)。@ 替换为 game_strings 升级条件文本。"""
    _KEY_MAP = [
        ("LOOT_043", "GAMEPLAY_AMETHYST_SPELLSTONE_1"),
        ("LOOT_507", "GAMEPLAY_DIAMOND_SPELLSTONE_1"),
        ("LOOT_051", "GAMEPLAY_JASPER_SPELLSTONE_1"),
        ("LOOT_526d", "GAMEPLAY_LOOT_526d_DARKNESS_1"),
        ("LOOT_503", "GAMEPLAY_ONYX_SPELLSTONE_1"),
        ("LOOT_091", "GAMEPLAY_PEARL_SPELLSTONE_1"),
        ("LOOT_103", "GAMEPLAY_RUBY_SPELLSTONE_1"),
        ("LOOT_064", "GAMEPLAY_SAPPHIRE_SPELLSTONE_1"),
        ("TOT_109t", "GAMEPLAY_TOT_109t_STASIS_DRAGON_1"),
        ("TRLA_1", "GAMEPLAY_TRLA_TROLL_SHRINE_1"),
    ]

    raw = card_data["CARD"]["m_textInHand"][locale]
    text = raw

    idx = text.find("@")
    if idx >= 0:
        card_id = card_data["CARD"].get("m_noteMiniGuid", "")
        key = ""
        for pattern, prefix in _KEY_MAP:
            if pattern in (card_id or ""):
                key = prefix
                break
        value = get_gs(locale, key, key)
        # C# 语义：截断 @ 之后的一切再替换（Substring(0, idx+1) + Replace）——
        # raw 的 @ 后本就带条件文本，不截断会重复两遍（bug 判例：法术玉石全族，2026-08-21）
        text = text[:idx] + value

    return common_pipeline(text)


def build_bg_quest(card_data: dict, locale: str = "zhCN") -> str:
    """BGQuestCardTextBuilder (type=32)。{0}→进度, {1}→unknown, {2}{3}→随从类型, @→截断。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})

    count = _get_tag(tags, 535)  # QUEST_PROGRESS_TOTAL
    text = raw.replace("{0}", str(count))

    if "{1}" in text:
        text = _fill_unknown(text, "{1}", locale)

    ref = MINION_TYPE_REF.get(locale, MINION_TYPE_REF["enUS"])
    if "{2}" in text:
        text = text.replace("{2}", ref)
    if "{3}" in text:
        text = text.replace("{3}", ref)

    # @ 处理：tag 1089 在静态数据恒为 0，始终截断
    idx = text.find("@")
    if idx >= 0:
        text = text[:idx]

    return common_pipeline(text)


def build_herald(card_data: dict, locale: str = "zhCN") -> str:
    """HeraldCardTextBuilder (type=43)。{0} → {兆示名}, {1} → SDN1。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    tags = card_data.get("tags", {})

    sdn1 = _get_tag(tags, 2)
    herald_name = get_gs(locale, 'GAMEPLAY_HERALD_DEFAULT', 'your Colossal')
    text = raw.replace("{0}", herald_name).replace("{1}", str(sdn1))
    return common_pipeline(text)


def build_silver_hand(card_data: dict, locale: str = "zhCN") -> str:
    """SilverHandCardTextBuilder (type=46)。EntityDef 路径：stats 固定 (1,1)。
    {0} → "1/1", {1} → ""（静态无 bonus 后缀）。"""
    raw = card_data["CARD"]["m_textInHand"][locale]
    text = common_pipeline(raw)
    text = text.replace("{0}", "1/1").replace("{1}", "")
    return text


# ═══════════════════════════════════════════════════════════════════════════════
# 注册表: CardTextBuilderType int → build 函数
# ═══════════════════════════════════════════════════════════════════════════════

BUILDERS: dict[int, Callable[[dict, str], str]] = {
    0:  build_default,                           # DEFAULT
    1:  build_jade_golem,                        # JADE_GOLEM
    2:  build_jade_golem,                        # JADE_GOLEM_TRIGGER (EntityDef 逻辑相同)
    3:  build_modular_entity,                    # MODULAR_ENTITY
    4:  build_kazakus_potion,                    # KAZAKUS_POTION_EFFECT
    5:  build_primordial_wand,                   # PRIMORDIAL_WAND
    6:  build_alternate_card_text,               # ALTERNATE_CARD_TEXT
    7:  build_script_data_num1,                  # SCRIPT_DATA_NUM_1
    8:  build_galakrond_counter,                 # GALAKROND_COUNTER
    9:  build_decorate,                          # DECORATE
    10: build_player_tag_threshold,              # PLAYER_TAG_THRESHOLD
    11: build_player_tag_threshold,              # ENTITY_TAG_THRESHOLD (逻辑相同)
    12: build_multiple_entity_names,             # MULTIPLE_ENTITY_NAMES
    13: build_gameplay_string,                   # GAMEPLAY_STRING
    14: build_modular_entity,                    # ZOMBEAST (EntityDef 返回空串)
    15: build_zombeast_enchantment,              # ZOMBEAST_ENCHANTMENT
    16: build_hidden_choice,                     # HIDDEN_CHOICE
    17: build_modular_entity,                    # INVESTIGATE (EntityDef 返回空串)
    18: build_reference_creator_entity,          # REFERENCE_CREATOR_ENTITY
    19: build_reference_script_data_num1_entity, # REFERENCE_SCRIPT_DATA_NUM_1_ENTITY
    20: build_reference_script_data_num1_num2_entity,  # REFERENCE_SCRIPT_DATA_NUM_1_NUM_2_ENTITY
    21: build_default,                           # UNDATAKAH_ENCHANT (走基类)
    22: build_default,                           # SPELL_DAMAGE_ONLY (静态无 spell bonus)
    23: build_reference_script_data_num1_num2_entity,  # DRUSTVAR_HORROR
    24: build_hidden_entity,                     # HIDDEN_ENTITY
    25: build_score_value_count_down,            # SCORE_VALUE_COUNT_DOWN
    26: build_script_data_num1_num2,             # SCRIPT_DATA_NUM_1_NUM_2
    27: build_default,                           # POWERED_UP (走基类)
    28: build_multi_alt_text_script_data_nums,   # MULTIPLE_ALT_TEXT_SCRIPT_DATA_NUMS
    29: build_reference_sdn1_entity_power,      # REFERENCE_SCRIPT_DATA_NUM_1_ENTITY_POWER
    30: build_reference_sdn1_card_dbid,         # REFERENCE_SCRIPT_DATA_NUM_1_CARD_DBID
    31: build_reference_sdn_card_race,          # REFERENCE_SCRIPT_DATA_NUM_CARD_RACE
    32: build_bg_quest,                         # BG_QUEST
    33: build_multi_alt_text_sdn6_card_dbid,     # MULTIPLE_ALT_TEXT_SCRIPT_DATA_NUMS_REF_SDN6_CARD_DBID
    34: build_default,                           # ZILLIAX_DELUXE_3000 (走 default)
    35: build_default,                           # REFERENCE_SCRIPT_DATA_NUM_1_NUM_2_ENTITY_POWER (走 default)
    36: build_battlegrounds_zilliax,             # BATTLEGROUNDS_ZILLIAX
    37: build_spell_absorb,                      # SPELL_ABSORB
    38: build_alt_text_sdn1_sdn2_entity_power,  # ALT_TEXT_REFERENCE_SCRIPT_DATA_NUM_1_NUM_2_ENTITY_POWER
    39: build_default,                           # REWIND_MECHANIC_CARD_TEXT_BUILDER (走 default)
    40: build_battlegrounds_tavern_spell,        # BATTLEGROUNDS_TAVERN_SPELL
    41: build_dynamic_keyword,                   # DYNAMIC_KEYWORD
    42: build_reference_sdn1_class,             # REFERENCE_SCRIPT_DATA_NUM_1_CLASS
    43: build_herald,                            # HERALD
    44: build_default,                           # ALTERNATE_CARD_TEXT_WITH_SCRIPT_DATA (走 default)
    45: build_battlegrounds_deep_blues,          # BATTLEGROUNDS_DEEP_BLUES_SPELL
    46: build_silver_hand,                       # SILVER_HAND_RECRUIT
    47: build_default,                           # UNIVERSAL — DSL 解析器 2000+ 行 C#，仅 1 张卡，不值得翻译到 Python
}
