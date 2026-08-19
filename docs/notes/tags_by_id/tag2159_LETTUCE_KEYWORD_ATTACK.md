# LETTUCE_KEYWORD_ATTACK (2159)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 869 条记录 (CARD_TAG 860 + KEYWORD_TEXT 1 + MODIFIED_LETTUCE_ABILITY_CARD_TAG 8) | `_query_card_tag.py` → 860 cards

## 机制

从名称和 KEYWORD_TEXT 推断：此 tag 是佣兵战纪（Mercenaries/Lettuce）模式中的"攻击"关键词标记。KEYWORD_TEXT 记录中 `m_noteDesc` 为 "Attack"，`m_name` 为 `GLOBAL_KEYWORD_ATTACK_MERC`，确认其为佣兵模式的攻击关键词——与标准模式的 ATTACK 不同，佣兵有独立的攻击关键词系统。

CARD_TAG 中 860 条记录，除 1 条外均为 `isReferenceTag: 1`、值均为 1，表明其为引用型布尔标记——卡牌通过此 tag 声明拥有佣兵"攻击"关键词。另有 8 条来自 `MODIFIED_LETTUCE_ABILITY_CARD_TAG` 的记录。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：829）
```csharp
LETTUCE_KEYWORD_ATTACK = 2159,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 860 | 859 条 isReferenceTag，1 条非引用；值均为 1（布尔标记） |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_ATTACK_MERC` — 佣兵攻击关键词文本键名，tooltipInitOrder: 101000 |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 8 | 佣兵模式的能力卡牌中使用 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_KEYWORD_SPELL_COMBO | 2160 | 相邻枚举值，同为佣兵关键词系列 |
| ATTACK | 47 | 标准模式的攻击 tag（编号相差悬殊），佣兵版本有独立的 tag 编号 |

推测 LETTUCE_KEYWORD 系列是佣兵模式专属的关键词体系，与标准模式关键词使用不同的 tag ID。
