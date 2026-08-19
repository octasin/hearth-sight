# PROPHECY (924)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards

## 机制

从名称和 KEYWORD_TEXT 数据推断：PROPHECY（预言）是一个关键词 tag，标记具有"预言"关键字的卡牌或效果。KEYWORD_TEXT 中有对应的本地化文本键（`GLOBAL_KEYWORD_PROPHECY`），说明此 tag 作为关键词在游戏 UI 中有专门显示。在炉石中，预言机制通常涉及从手牌中触发某种效果。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义

```csharp
PROPHECY = 924,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | 关键词文本键名：`GLOBAL_KEYWORD_PROPHECY`，tooltip 初始化顺序 49000 |

PROPHECY 不在任何卡牌的 CARD_TAG 中（0 条），但有一条 KEYWORD_TEXT 记录——说明游戏有为其准备的关键词本地化文本，可能用于运行时动态赋予（如通过 power 脚本）。

## 关联 tag

无明确关联 tag。从命名推断，可能与触发类 tag（如 TRIGGER_VISUAL）存在关联（推测，从命名模式推断）。
