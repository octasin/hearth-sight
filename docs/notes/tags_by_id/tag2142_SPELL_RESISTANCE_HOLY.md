# SPELL_RESISTANCE_HOLY (2142)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 3 条记录 (CARD_TAG 2 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 2 cards

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是"神圣法术抗性"关键词标记。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Holy Resistance"，`m_name` 为 `GLOBAL_KEYWORD_SPELLRESISTANCE_HOLY`，确认其对应游戏内的"神圣抗性"关键词。推测：带有此 tag 的随从对神圣派系的法术有减伤效果。

CARD_TAG 中全部 2 条记录均为 `isReferenceTag: 1`、值为 1，表明其为布尔型引用 tag。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义
```csharp
SPELL_RESISTANCE_HOLY = 2142,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | 全部 isReferenceTag=1，值均为 1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLRESISTANCE_HOLY` — 关键词文本键名，tooltipInitOrder: 28000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELL_RESISTANCE_ARCANE | 2138 | 同系列法术抗性 tag，奥术对应 |
| SPELL_RESISTANCE_FIRE | 2139 | 同系列法术抗性 tag，火焰对应 |
| SPELL_RESISTANCE_FROST | 2140 | 同系列法术抗性 tag，冰霜对应 |
| SPELL_RESISTANCE_NATURE | 2141 | 同系列法术抗性 tag（相邻枚举值），自然对应 |

此系列 tag ID 连续（2138-2142），对应五种法术派系抗性。
