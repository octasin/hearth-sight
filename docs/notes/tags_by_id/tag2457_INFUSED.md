# INFUSED (2457)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 29 条记录 (CARD_TAG.json + KEYWORD_TEXT.json) | `_query_card_tag.py` -> 28 cards

## 机制

dbf 数据：28 张卡牌的 CARD_TAG 中配置了 INFUSED，另有 1 条 KEYWORD_TEXT 记录提供关键词文本。

从名称推断：此 tag 是"注能"（Infused）关键词标记。Infused 是"纳斯利亚堡的悬案"扩展包引入的关键词——在注能卡牌在手牌中时，每有一个友方随从死亡，卡牌会获得注能计数；达到注能要求后，卡牌获得强化效果。此 tag 标记卡牌拥有注能关键词。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：1659）
```csharp
INFUSED,
```
注意：枚举值隐式自增（与 COLOSSAL 系列相邻，约在 2249-2456 区间内）。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 28 | 标记拥有注能关键词的卡牌；0 isReferenceTag；0 isPowerKeywordTag |
| KEYWORD_TEXT | 1 | 提供"注能"关键词的游戏内文本 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CORRUPT | -- | 同类——"腐化"关键词，同为手牌中计数触发的强化机制 |
| SPELLBURST | -- | 同类推测——同扩展包关键词，类似的一次性触发机制 |
