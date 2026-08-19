# TOOL (1722)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT)
> `_query_card_tag.py` → 0 cards

## 机制

此 tag 是"工具"（Tool）关键词的标识。从 KEYWORD_TEXT 记录推断，它是用于标记卡牌属于"工具"类型的游戏术语。GLOBAL_KEYWORD_TOOL 定义了其关键词文本。

客户端代码不可得——无 HasTag/GetTag/SetTag 引用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1397）
```csharp
TOOL = 1722,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | 关键词定义：`GLOBAL_KEYWORD_TOOL` / `GLOBAL_KEYWORD_TOOL_TEXT`，tooltip 顺序 98000 |

此 tag 不在任何卡牌的 CARD_TAG 中（0 条 CARD_TAG 记录），仅作为关键词定义存在于 KEYWORD_TEXT 中。

## 关联 tag

无明确关联 tag。
