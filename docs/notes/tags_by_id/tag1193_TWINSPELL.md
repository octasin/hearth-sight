# TWINSPELL (1193)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 46 条记录 (CARD_TAG.json, KEYWORD_TEXT.json) | `_query_card_tag.py` → 45 cards

## 机制

从名称和 KEYWORD_TEXT 数据推断，TWINSPELL（双生法术）是炉石的关键词机制：具有双生法术关键词的法术牌在使用后，会将一张无法再次复制的复制品加入手牌。即一张双生法术可以施放两次——第一次使用原版，第二次使用复制品。

此 tag 在 CARD_TAG 中记录了 45 张卡牌（全部 value=1），其中 0 条 isReferenceTag、0 条 isPowerKeywordTag——说明所有记录都是直接设置而非引用，且此 tag 的 keyword 展示可能由 KEYWORD_TEXT 单独驱动。KEYWORD_TEXT 中有 `GLOBAL_KEYWORD_TWINSPELL` / `GLOBAL_KEYWORD_TWINSPELL_TEXT` 的本地化文本键。

客户端代码中未找到 HasTag/GetTag/SetTag 调用——双生法术的复制逻辑由服务端处理。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1399）
```csharp
TWINSPELL = 1193,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 45 | 全部 value=1（布尔开启）；isReferenceTag=0, isPowerKeywordTag=0 |
| KEYWORD_TEXT | 1 | 关键词文本键 `GLOBAL_KEYWORD_TWINSPELL` → `GLOBAL_KEYWORD_TWINSPELL_TEXT`，noteDesc="Twinspell" |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TWINSPELLPENDING | 1269 | 同一系统——标记双生法术的复制品是否待生成 |
| CREATED_BY_TWINSPELL | 3432 | 同一系统——标记卡牌由双生法术效果创建 |
| DEPRECATED_TWINSPELL_COPY | 1186 | 同一系统——旧版双生法术复制标记（已弃用） |
