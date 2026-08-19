# BACON_PASS_TOOLTIP (3321)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 43 records (CARD_TAG 42 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 42 cards

## 机制

从 dbf 数据可知：KEYWORD_TEXT 中此 tag 的关键词文本键为 `GLOBAL_KEYWORD_BACON_PASS`（游戏内显示 "Pass"），描述文本键为 `GLOBAL_KEYWORD_BACON_PASS_TEXT`（描述 "Send to your teammate's hand."）。CARD_TAG 中 42 条记录，全部值=1，全部 isReferenceTag=1。

从名称推断：BACON_PASS_TOOLTIP 是酒馆战棋双人模式（Battlegrounds Duos）中"传递"（Pass）功能的 tooltip 显示控制 tag——标记哪些卡牌的 tooltip 应显示"可传递给队友"的提示。42 条记录全部 isReferenceTag=1 表明此 tag 通过 dbf 引用系统间接关联到卡牌。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2121）
```csharp
BACON_PASS_TOOLTIP = 3321,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 42 | 全部值=1，全部 isReferenceTag=1，isPowerKeywordTag=0 |
| KEYWORD_TEXT | 1 | 关键词文本键 GLOBAL_KEYWORD_BACON_PASS，tooltip 排序 153000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_DUO_PASSABLE | 3178 | 同属双人模式传递系统——BACON_DUO_PASSABLE 标记实体是否可被传递；BACON_PASS_TOOLTIP 控制传递相关的 tooltip 显示 |
