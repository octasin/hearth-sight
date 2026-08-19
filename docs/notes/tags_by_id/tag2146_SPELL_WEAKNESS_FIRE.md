# SPELL_WEAKNESS_FIRE (2146)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 20 条记录 (CARD_TAG 19 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 19 cards

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是"火焰法术弱点"关键词标记——与火焰抗性相反，表示对火焰派系法术的**易伤**。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Fire Weakness"，`m_name` 为 `GLOBAL_KEYWORD_SPELLWEAKNESS_FIRE`，确认其为"火焰弱点"关键词。推测：带有此 tag 的随从受到火焰派系法术的伤害增加。

CARD_TAG 中全部 19 条记录均为 `isReferenceTag: 1`、值为 1，表明其为布尔型引用 tag。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义
```csharp
SPELL_WEAKNESS_FIRE = 2146,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 19 | 全部 isReferenceTag=1，值均为 1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLWEAKNESS_FIRE` — 关键词文本键名，tooltipInitOrder: 32000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELL_RESISTANCE_FIRE | 2139 | 相反机制：抗性对应减伤，弱点对应易伤。均为火焰派系 |
| SPELL_WEAKNESS_ARCANE | 2145 | 同系列法术弱点 tag（ID 范围 2145-2148），奥术对应 |
| SPELL_WEAKNESS_FROST | 2147 | 同系列（相邻枚举值），冰霜对应 |
| SPELL_WEAKNESS_NATURE | 2148 | 同系列，自然对应 |

此系列与 RESISTANCE 系列（2138-2144）对应，但仅覆盖四个派系（奥术/火焰/冰霜/自然）。
