# BACON_BUY_BUDDY (2937)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 2 records (CARD_TAG 1 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 1 card

## 机制

从 dbf 数据可知：KEYWORD_TEXT 中此 tag 的关键词文本键为 `GLOBAL_KEYWORD_BACON_BUY_BUDDY`（游戏内显示 "Get your Buddy"），描述文本键为 `GLOBAL_KEYWORD_BACON_BUY_BUDDY_TEXT`（描述 "Win/Tie - Costs (3) less; Loss - Costs (2) less"）。CARD_TAG 中 1 条记录（cardId 78380，值=1）。

从名称推断：BACON_BUY_BUDDY 是酒馆战棋（"Bacon" 为 Battlegrounds 开发代号）中"购买伙伴"的 tag，标记伙伴卡牌的获取机制——伙伴费用根据上一场战斗结果动态减免。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：549）
```csharp
BACON_BUY_BUDDY = 2937,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | cardId 78380，值=1，isReferenceTag=0，isPowerKeywordTag=0 |
| KEYWORD_TEXT | 1 | 关键词文本键 GLOBAL_KEYWORD_BACON_BUY_BUDDY，tooltip 排序 55000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_BUY_BUDDY_2 | 2938 | 配对 tag——标记获取 2 个伙伴，枚举中紧随 2937 |
