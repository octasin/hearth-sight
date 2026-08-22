"""card_tag value/ref_value 翻译真值表——全仓唯一规则定义。

转录自游戏反编译源（L1 证据链）：artifacts/full_cs/EntityDef.cs
LoadTagFromDBF_SetTags（:327-345）+ CardTagDbfRecord.cs 列映射（:61-84，
IS_REFERENCE_TAG / IS_POWER_KEYWORD_TAG）。权威叙述见 docs/notes/dbf结构.md
「dll 读取语义」节。

唯一运行调用方 = card_tag 管线写路径（物化时刻）。查询侧——SQL 消费端与
record 层——一律读 card_tag.value / ref_value 列，零现算；一致性由
scripts/verify_card_tag_consistency.py 对账（决策
architecture/2026-08-23-tag-value-single-read-point.md）。
"""


def compute_tag_values(origin_value, is_power_keyword, is_reference):
    """Translate C# EntityDef.LoadTagFromDBF_SetTags logic to value/ref_value.

    | is_reference | is_power_keyword | value          | ref_value      |
    | FALSE        | —                | origin_value   | NULL           |
    | TRUE         | TRUE             | origin_value   | origin_value   |
    | TRUE         | FALSE            | 0              | origin_value   |
    """
    if is_reference:
        if is_power_keyword:
            return origin_value, origin_value
        else:
            return 0, origin_value
    else:
        return origin_value, None
