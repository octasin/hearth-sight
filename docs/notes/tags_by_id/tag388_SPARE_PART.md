# SPARE_PART (388)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 10 条记录 (CARD_TAG.json, KEYWORD_TEXT.json) | `_query_card_tag.py` → 9 cards

## 机制

从名称推断，此 tag 标记卡牌为"零件"（Spare Part）。零件牌是一种特殊的 token 法术牌，提供小型一次性效果，通常由其他卡牌效果生成并置入手牌。KEYWORD_TEXT 中有关键词定义（`GLOBAL_KEYWORD_SPAREPART`），说明这是游戏内的正式关键词。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用，写入和读取均由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1187）
```csharp
SPARE_PART = 388,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 9 | 所有记录值均为 1，isReferenceTag 均为 1（全为引用 tag），涉及 9 张不同卡牌 |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_SPAREPART`，文本引用 `GLOBAL_KEYWORD_SPAREPART_TEXT` |

## 关联 tag

无明确关联 tag。
