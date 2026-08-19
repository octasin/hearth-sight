# SPELL_WEAKNESS_HOLY (2149)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 2 条记录 (CARD_TAG 1 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 1 card

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是"神圣法术弱点"关键词标记。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Holy Weakness"，`m_name` 为 `GLOBAL_KEYWORD_SPELLWEAKNESS_HOLY`，确认其为"神圣弱点"关键词。推测：带有此 tag 的随从受到神圣派系法术的伤害增加。

CARD_TAG 中仅 1 条记录（isReferenceTag: 1，值=1），表明此 tag 目前仅在一张卡牌上使用——推测为较新的关键词或测试性机制。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义
```csharp
SPELL_WEAKNESS_HOLY = 2149,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | isReferenceTag=1，值=1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLWEAKNESS_HOLY` — 关键词文本键名，tooltipInitOrder: 35000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELL_RESISTANCE_HOLY | 2142 | 相反机制：抗性对应减伤，弱点对应易伤。均为神圣派系 |
| SPELL_WEAKNESS_ARCANE | 2145 | 同系列法术弱点 tag（ID 范围 2145-2151），奥术对应 |
| SPELL_WEAKNESS_SHADOW | 2150 | 同系列（相邻枚举值），暗影对应 |
| SPELL_WEAKNESS_FEL | 2151 | 同系列，邪能对应 |

此系列覆盖七种法术派系弱点（2145-2151）。
