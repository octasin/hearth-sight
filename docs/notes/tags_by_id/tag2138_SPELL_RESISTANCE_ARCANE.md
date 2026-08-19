# SPELL_RESISTANCE_ARCANE (2138)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 6 条记录 (CARD_TAG 5 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 5 cards

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是"奥术法术抗性"关键词标记。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Arcane Resistance"，`m_name` 为 `GLOBAL_KEYWORD_SPELLRESISTANCE_ARCANE`，`m_refText` 为 `GLOBAL_KEYWORD_SPELLRESISTANCE_ARCANE_REF_TEXT`，确认其对应游戏内的"奥术抗性"关键词。推测：带有此 tag 的随从对奥术派系的法术有减伤效果。

CARD_TAG 中全部 5 条记录均为 `isReferenceTag: 1`、值为 1，表明其为布尔型引用 tag。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：801）
```csharp
SPELL_RESISTANCE_ARCANE = 2138,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 5 | 全部 isReferenceTag=1，值均为 1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLRESISTANCE_ARCANE` — 关键词文本键名，tooltipInitOrder: 24000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELL_RESISTANCE_FIRE | 2139 | 同系列法术抗性 tag（相邻枚举值），火系对应 |

相邻枚举值 `SPELL_RESISTANCE_FIRE = 2139`，属于同一法术派系抗性系列。
