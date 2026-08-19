# SPELL_RESISTANCE_SHADOW (2143)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 15 条记录 (CARD_TAG 8 + KEYWORD_TEXT 1 + MODIFIED_LETTUCE_ABILITY_CARD_TAG 6) | `_query_card_tag.py` → 8 cards

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是"暗影法术抗性"关键词标记。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Shadow Resistance"，`m_name` 为 `GLOBAL_KEYWORD_SPELLRESISTANCE_SHADOW`，确认其对应游戏内的"暗影抗性"关键词。推测：带有此 tag 的随从对暗影派系的法术有减伤效果。

CARD_TAG 中全部 8 条记录均为 `isReferenceTag: 1`、值为 1，表明其为布尔型引用 tag。另有 6 条来自 `MODIFIED_LETTUCE_ABILITY_CARD_TAG` 的记录（值均为 1），表明此 tag 也在佣兵战纪模式的能力卡牌中引用。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义
```csharp
SPELL_RESISTANCE_SHADOW = 2143,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 8 | 全部 isReferenceTag=1，值均为 1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLRESISTANCE_SHADOW` — 关键词文本键名，tooltipInitOrder: 29000 |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 6 | 佣兵战纪模式的能力卡牌中使用 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELL_RESISTANCE_ARCANE | 2138 | 同系列法术抗性 tag（ID 范围 2138-2144），奥术对应 |
| SPELL_RESISTANCE_FIRE | 2139 | 同系列，火焰对应 |
| SPELL_RESISTANCE_FROST | 2140 | 同系列，冰霜对应 |
| SPELL_RESISTANCE_NATURE | 2141 | 同系列，自然对应 |
| SPELL_RESISTANCE_HOLY | 2142 | 同系列，神圣对应 |
| SPELL_RESISTANCE_FEL | 2144 | 同系列（相邻枚举值），邪能对应 |

此系列 tag 覆盖七种法术派系抗性（2138-2144）。
