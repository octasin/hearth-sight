# LOCATION_ACTION_COST (2352)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 1 条记录 (CARD_TAG.json) | `_query_card_tag.py` -> 1 cards

## 机制

dbf 数据：1 张卡牌（cardId 115631）的 CARD_TAG 中 LOCATION_ACTION_COST = 0，无 isReferenceTag 或 isPowerKeywordTag 记录。

从名称推断：此 tag 与地标（Location）卡牌的行动（Action）费用相关。Location 是炉石的一种卡牌类型——放置到场上后，可以每回合以一定费用触发其行动效果（类似可重复使用的法术）。LOCATION_ACTION_COST 可能用于配置或覆盖某一地标卡牌的行动费用值。dbf 仅 1 条记录且值为 0，推测该卡牌可能为测试占位或默认值继承场景。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：479）
```csharp
LOCATION_ACTION_COST = 2352,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | cardId 115631，值为 0；0 isReferenceTag；0 isPowerKeywordTag |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LOCATION | -- | 同类推测——标记卡牌为地标类型的 tag，与地标行动费用 tag 同系统 |
