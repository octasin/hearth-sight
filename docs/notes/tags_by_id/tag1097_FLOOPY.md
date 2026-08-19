# FLOOPY (1097)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT) | `_query_card_tag.py` → 0 cards

## 机制

从名称和 KEYWORD_TEXT 数据推断：FLOOPY 是卡牌关键词标记，对应游戏内关键词 `GLOBAL_KEYWORD_FLOOPY`。KEYWORD_TEXT 的 noteDesc 为 "Flobbidinous Floop"（弗洛普的神奇黏液——炉石传说中砰砰计划版本的传说随从），tooltip 顺序为 5000。推测此 tag 标记具有"Floop"相关效果的卡牌——Floop 的效果通常与"复制手牌中的法术"相关。CARD_TAG 无记录，说明此 tag 不在卡牌的静态数据中，可能是运行时由服务端写入的关键词显示标记。客户端代码不可得。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：683）
```csharp
FLOOPY = 1097,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | 键名 `GLOBAL_KEYWORD_FLOOPY`，文本键 `GLOBAL_KEYWORD_FLOOPY_TEXT`，noteDesc "Flobbidinous Floop"，tooltip 顺序 5000 |

此 tag 不在任何卡牌的 CARD_TAG 中，仅出现在 KEYWORD_TEXT 中。

## 关联 tag

无明确关联 tag。
