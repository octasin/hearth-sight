# CORRUPTED_CARD (1551)

> **Tier 2** 🔴 纯服务端 | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 40 条记录 (CARD_TAG 37 + KEYWORD_TEXT 1 + SUBSET_RULE 2)

## 机制

dbf 中 KEYWORD_TEXT 记录了 CORRUPTED_CARD 关键词文本，37 张卡牌在 CARD_TAG 中配置了此 tag。从名称推断，"CORRUPTED_CARD" 标记"腐蚀"（Corrupt）关键词——这是"贫瘠之地的锤炼"扩展引入的关键词：当使用一张法力值消耗更高的卡牌时，手牌中的可腐蚀卡牌升级为腐蚀形态。

推测此 tag 有三种用途：(1) 标记卡牌本身可被腐蚀；(2) 标记卡牌为已腐蚀版本（升级后的形态）；(3) 关键词 tooltip 文本的查找键。客户端无代码引用，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1613）
```csharp
CORRUPTED_CARD = 1551,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 37 | 37 张卡牌配置 |
| KEYWORD_TEXT | 1 | 关键词文本参考 |
| SUBSET_RULE | 3 | 子集规则引用 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CORRUPT | 1101 | 同机制——腐蚀关键词本体（推测） |
