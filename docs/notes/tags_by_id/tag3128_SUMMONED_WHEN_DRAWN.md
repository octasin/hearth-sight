# SUMMONED_WHEN_DRAWN (3128)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 6 records (CARD_TAG 5 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 5 cards

## 机制

从 dbf 数据可知：KEYWORD_TEXT 中此 tag 的关键词文本键为 `GLOBAL_KEYWORD_SUMMONED_WHEN_DRAWN`（游戏内显示 "Summoned When Drawn"），描述文本键为 `GLOBAL_KEYWORD_SUMMONED_WHEN_DRAWN_TEXT`（描述 "Summons itself when drawn, then draw another card."）。CARD_TAG 中 5 条记录（cardId: 114884, 115184, 117700, 119563, 97529），全部值=1，全部 isReferenceTag=1，其中 2 条同时为 isPowerKeywordTag=1。

从名称推断：SUMMONED_WHEN_DRAWN 是"抽到时召唤"关键词 tag。带有此 tag 的卡牌从牌库被抽到时直接召唤到场上并额外抽一张牌，而非进入手牌。与 CASTS_WHEN_DRAWN (1077) 的区别在于前者触发"召唤"（仅放置随从），后者触发"施放"（执行战吼等打出效果）。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2111）
```csharp
SUMMONED_WHEN_DRAWN = 3128,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 5 | 全部 cardId 值=1，全部 isReferenceTag=1，2 条 isPowerKeywordTag=1 |
| KEYWORD_TEXT | 1 | 关键词文本键 GLOBAL_KEYWORD_SUMMONED_WHEN_DRAWN，tooltip 排序 135000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CASTS_WHEN_DRAWN | 1077 | 同类机制——"抽到时施放"（执行打出效果）vs"抽到时召唤"（仅放置随从） |
