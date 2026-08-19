# SPELL_RESISTANCE_FIRE (2139)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 22 条记录 (CARD_TAG 13 + KEYWORD_TEXT 1 + MODIFIED_LETTUCE_ABILITY_CARD_TAG 8) | `_query_card_tag.py` → 13 cards

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是"火焰法术抗性"关键词标记。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Fire Resistance"，`m_name` 为 `GLOBAL_KEYWORD_SPELLRESISTANCE_FIRE`，`m_refText` 为 `GLOBAL_KEYWORD_SPELLRESISTANCE_FIRE_REF_TEXT`，确认其对应游戏内的"火焰抗性"关键词。推测：带有此 tag 的随从对火焰派系的法术有减伤效果。

CARD_TAG 中全部 13 条记录均为 `isReferenceTag: 1`、值为 1，表明其为布尔型引用 tag。另有 8 条来自 `MODIFIED_LETTUCE_ABILITY_CARD_TAG` 的记录，表明此 tag 也在佣兵战纪（Mercenaries）模式的能力卡牌中使用。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：803）
```csharp
SPELL_RESISTANCE_FIRE,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 13 | 全部 isReferenceTag=1，值均为 1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLRESISTANCE_FIRE` — 关键词文本键名，tooltipInitOrder: 25000 |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 8 | 佣兵战纪模式的能力卡牌中使用 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELL_RESISTANCE_ARCANE | 2138 | 同系列法术抗性 tag（相邻枚举值），奥术对应 |

相邻枚举值 `SPELL_RESISTANCE_ARCANE = 2138`，属于同一法术派系抗性系列。另有 `SPELL_SCHOOL_ARCANE` (1083)、`SPELL_SCHOOL_FIRE` (1085) 等法术派系 tag 与之功能相关。
