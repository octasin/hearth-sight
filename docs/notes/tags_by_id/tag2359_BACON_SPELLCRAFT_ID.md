# BACON_SPELLCRAFT_ID (2359)

> **Tier 2** | `_query_tag_index.py` -> 无客户端代码 | `_query_dbf_tag.py` -> 108 条记录 (CARD_TAG.json + KEYWORD_TEXT.json) | `_query_card_tag.py` -> 107 cards

## 机制

dbf 数据：107 张卡牌的 CARD_TAG 中配置了 BACON_SPELLCRAFT_ID，值域为其他卡牌 ID（引用型 tag）；另有 1 条 KEYWORD_TEXT 记录提供关键词文本。

从名称推断：此 tag 是酒馆战棋（Battlegrounds，内部代号 BACON）的"法术工艺"（Spellcraft）系统标记。Spellcraft 是酒馆战棋的关键词——拥有此关键词的随从会获得一张特定法术牌。BACON_SPELLCRAFT_ID 的值引用该随从关联的法术牌 ID，用于在游戏中生成对应的法术牌。客户端代码不可得，写入由服务端控制。

## 代码引用

### GAME_TAG.cs -- 枚举定义（行：1729）
```csharp
BACON_SPELLCRAFT_ID = 2359,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 107 | 值为其他卡牌 ID（引用型 tag）；0 isReferenceTag；0 isPowerKeywordTag |
| KEYWORD_TEXT | 1 | 提供 Spellcraft 关键词的游戏内文本 |

注意：CARD_TAG 的值不是 0 或 1，而是其他卡牌的 ID——这是一个引用型 tag，指向随从关联的法术牌。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLCRAFT | -- | 同类推测——Spellcraft 关键词标记 tag（区分 BACON_SPELLCRAFT_ID 的引用语义） |
| BACON_HAS_SPELLCRAFT | -- | 同类推测——酒馆战棋中标记随从拥有 Spellcraft 能力的 tag |
