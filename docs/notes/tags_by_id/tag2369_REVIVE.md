# REVIVE (2369)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 37 条记录 (CARD_TAG.json + KEYWORD_TEXT.json) | `_query_card_tag.py` -> 36 cards

## 机制

dbf 数据：36 张卡牌的 CARD_TAG 中 REVIVE = 1，其中部分标记为 isReferenceTag（引用型 tag 语义）。另有 1 条 KEYWORD_TEXT 记录提供关键词文本。

从名称推断：此 tag 标记卡牌拥有"复生"（Revive）关键词。复生是炉石的关键词——拥有复生的随从在第一次死亡后会以 1 点生命值复活。36 张卡牌在 dbf 中被标记为此关键词，KEYWORD_TEXT 提供了游戏内展示的文本。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：863）
```csharp
REVIVE = 2369,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 36 | 值均为 1；部分 isReferenceTag=1；0 isPowerKeywordTag |
| KEYWORD_TEXT | 1 | 提供"复生"关键词的游戏内文本 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DEATHRATTLE | -- | 同系统推测——复生本质上是"第一次死亡后触发的亡语"，与亡语系统关联 |
