# ETHEREAL (880)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards

## 机制

从名称和 KEYWORD_TEXT 数据推断：ETHEREAL（虚灵）是一个关键词 tag，标记具有"虚灵"关键字的随从。KEYWORD_TEXT 中有对应的本地化文本键（`GLOBAL_KEYWORD_ETHEREAL`），说明此 tag 作为关键词在游戏 UI 中有专门显示。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义

```csharp
ETHEREAL = 880,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | 关键词文本键名：`GLOBAL_KEYWORD_ETHEREAL`，tooltip 初始化顺序 50000 |

ETHEREAL 不在任何卡牌的 CARD_TAG 中（0 条），但有一条 KEYWORD_TEXT 记录——说明游戏有为其准备的关键词本地化文本，可能用于运行时动态赋予。

## 关联 tag

无明确关联 tag。KEYWORD_TEXT 记录表明这是一个独立的关键词。
