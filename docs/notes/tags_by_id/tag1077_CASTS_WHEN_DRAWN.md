# CASTS_WHEN_DRAWN (1077)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 66 条记录 (CARD_TAG.json, KEYWORD_TEXT.json) | `_query_card_tag.py` → 65 cards

## 机制

从名称和 KEYWORD_TEXT 数据推断，CASTS_WHEN_DRAWN（抽到时施放）是炉石的关键词能力，标记一张法术牌在被抽到时自动施放（而不是加入手牌）。这是"灵魂残片"（Soul Fragment）、"炸弹"（Bomb）、"瘟疫"（Plague）等可洗入牌库的负面/正面法术牌的通用机制——当玩家抽到这些牌时，法术自动施放其效果，然后玩家继续抽牌。

此 tag 在 CARD_TAG 中记录了 65 张卡牌（全部 value=1，布尔型），其中 62 条标记为 `isPowerKeywordTag`（游戏内关键词），3 条标记为 `isReferenceTag`。KEYWORD_TEXT 中有 `GLOBAL_KEYWORD_CASTS_WHEN_DRAWN` / `GLOBAL_KEYWORD_CASTS_WHEN_DRAWN_TEXT` 的本地化文本键。

客户端代码中未找到 HasTag/GetTag/SetTag 调用——抽到时施放的触发和结算由服务端处理。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1383）
```csharp
CASTS_WHEN_DRAWN = 1077,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 65 | 全部 value=1（布尔开启）；62 条 isPowerKeywordTag，3 条 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键 `GLOBAL_KEYWORD_CASTS_WHEN_DRAWN` → `GLOBAL_KEYWORD_CASTS_WHEN_DRAWN_TEXT`，noteDesc="Casts When Drawn" |

## 关联 tag

无明确关联 tag。
