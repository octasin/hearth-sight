# SPELL_WEAKNESS_SHADOW (2150)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 16 条记录 (CARD_TAG 15 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 15 cards

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是"暗影法术弱点"关键词标记。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Shadow Weakness"，`m_name` 为 `GLOBAL_KEYWORD_SPELLWEAKNESS_SHADOW`，确认其为"暗影弱点"关键词。推测：带有此 tag 的随从受到暗影派系法术的伤害增加。

CARD_TAG 中全部 15 条记录均为 `isReferenceTag: 1`、值为 1，表明其为布尔型引用 tag。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义
```csharp
SPELL_WEAKNESS_SHADOW = 2150,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 15 | 全部 isReferenceTag=1，值均为 1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLWEAKNESS_SHADOW` — 关键词文本键名，tooltipInitOrder: 36000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELL_RESISTANCE_SHADOW | 2143 | 相反机制：抗性对应减伤，弱点对应易伤。均为暗影派系 |
| SPELL_WEAKNESS_ARCANE | 2145 | 同系列法术弱点 tag（ID 范围 2145-2151），奥术对应 |
| SPELL_WEAKNESS_HOLY | 2149 | 同系列（相邻枚举值），神圣对应 |
| SPELL_WEAKNESS_FEL | 2151 | 同系列（相邻枚举值），邪能对应 |

此系列覆盖七种法术派系弱点（2145-2151）。
