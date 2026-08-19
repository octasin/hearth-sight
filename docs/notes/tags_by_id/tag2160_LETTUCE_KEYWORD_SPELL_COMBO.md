# LETTUCE_KEYWORD_SPELL_COMBO (2160)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 66 条记录 (CARD_TAG 65 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 65 cards

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是佣兵战纪（Mercenaries/Lettuce）模式中的"法术连击"关键词标记。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Spell Combo"，`m_name` 为 `GLOBAL_KEYWORD_SPELLCOMBO_MERC`，确认其为佣兵模式的法术连击关键词——类似标准模式的 COMBO 机制但适用于佣兵的法术。

CARD_TAG 中 65 条记录：45 条 `isReferenceTag: 1`、20 条 `isPowerKeywordTag: 1`，值均为 1。与常见关键词不同，有相当比例（20/65 ≈ 31%）的记录是 `isPowerKeywordTag`——推测此 tag 不仅作为引用标记，也作为 Power 脚本中的逻辑条件。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：831）
```csharp
LETTUCE_KEYWORD_SPELL_COMBO,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 65 | 45 条 isReferenceTag + 20 条 isPowerKeywordTag；值均为 1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_SPELLCOMBO_MERC` — 佣兵法术连击关键词文本键名，tooltipInitOrder: 102000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_KEYWORD_ATTACK | 2159 | 相邻枚举值，同为佣兵关键词系列 |
| COMBO | 219 | 标准模式的连击 tag——佣兵版本有独立的 tag ID 和机制（专用于法术） |

推测 LETTUCE_KEYWORD 系列是佣兵模式专属的关键词体系，与标准模式关键词使用不同的 tag ID。
