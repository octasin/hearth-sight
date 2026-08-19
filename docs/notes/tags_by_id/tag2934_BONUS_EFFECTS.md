# BONUS_EFFECTS (2934)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 23 条记录 (CARD_TAG.json, KEYWORD_TEXT.json)
> `_query_card_tag.py` → 22 cards

## 机制

dbf 中有 22 条 CARD_TAG 记录，全部值为 1、全部 `isReferenceTag: true`，分布在 22 张不同卡牌上。另有 1 条 KEYWORD_TEXT 记录，关键词文本键名为 `GLOBAL_KEYWORD_BONUSEFFECTS`，对应的游戏内文本键为 `GLOBAL_KEYWORD_BONUSEFFECTS_TEXT`，描述为 "Bonus Effects"。

从名称和 dbf 数据推断：此 tag 标记卡牌具有"奖励效果"关键词，推测在卡牌文本中以高亮关键词形式展示。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1677）

```csharp
BONUS_EFFECTS = 2934,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 22 | 全部值 = 1，全部 isReferenceTag: true，分布在 22 张不同卡牌 |
| KEYWORD_TEXT | 1 | m_name: `GLOBAL_KEYWORD_BONUSEFFECTS`, m_noteDesc: "Bonus Effects", m_text: `GLOBAL_KEYWORD_BONUSEFFECTS_TEXT` |

## 关联 tag

推测与以下关键词 tag 模式相似（同为 `GLOBAL_KEYWORD_*` 格式的关键词标记）：

| Tag | ID | 关联方式 |
|-----|-----|---------|
| 无明确关联 tag | — | 同一 dbf KEYWORD_TEXT 表中有其他关键词 tag，但与此 tag 无直接交叉引用 |
