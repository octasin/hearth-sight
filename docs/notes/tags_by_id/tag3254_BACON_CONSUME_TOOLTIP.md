# BACON_CONSUME_TOOLTIP (3254)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 2 条记录 (CARD_TAG.json, KEYWORD_TEXT.json)
> `_query_card_tag.py` → 1 cards

## 机制

dbf 中有 1 条 CARD_TAG 记录（值 = 1，isReferenceTag: true）和 1 条 KEYWORD_TEXT 记录。关键词文本键名为 `GLOBAL_KEYWORD_BACON_CONSUME`，描述为 "Consume"，对应的游戏内文本键为 `GLOBAL_KEYWORD_BACON_CONSUME_TEXT`。

从名称和 dbf 数据推断：此 tag 是酒馆战棋（BACON = Battlegrounds）中"吞噬"（Consume）关键词的工具提示标记。推测在酒馆战棋模式中，具有此关键词的卡牌在悬浮提示中显示"吞噬"效果说明。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1837）

```csharp
BACON_CONSUME_TOOLTIP = 3254,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | 值 = 1，isReferenceTag: true，仅 1 张卡牌 |
| KEYWORD_TEXT | 1 | m_name: `GLOBAL_KEYWORD_BACON_CONSUME`, m_noteDesc: "Consume" |

## 关联 tag

无明确关联 tag。推测与酒馆战棋其他 BACON_ 前缀 tag 同属战棋模式体系。
