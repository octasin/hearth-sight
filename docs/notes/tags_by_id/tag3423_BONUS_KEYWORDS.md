# BONUS_KEYWORDS (3423)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 36 条记录 (CARD_TAG + KEYWORD_TEXT) | `_query_card_tag.py` → 35 cards

## 机制

从名称推断：BONUS_KEYWORDS 推测是 Battlegrounds 模式中标记某卡牌拥有"额外关键词"的 tag。当随从获得额外关键词（如嘲讽、圣盾、风怒等战斗增益关键词）时，此 tag 被设为 1。

dbf 记录全部为 isReferenceTag（35/35），值全为 1，说明此 tag 用作引用标记——卡牌被标记为 "has bonus keywords"，而非存储具体关键词内容。KEYWORD_TEXT 中的文本键为 `GLOBAL_KEYWORD_BACON_BONUS_KEYWORDS`，确认了其 Battlegrounds 语境。

客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：2181）
```csharp
BONUS_KEYWORDS = 3423,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 35 | 全为 isReferenceTag，值全为 1 |
| KEYWORD_TEXT | 1 | 文本键：`GLOBAL_KEYWORD_BACON_BONUS_KEYWORDS` / `GLOBAL_KEYWORD_BACON_BONUS_KEYWORDS_TEXT`；noteDesc: "Bonus Keywords" |

## 关联 tag

无明确关联 tag。
