# LETTUCE_REFRESH (2312)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 52 条记录 (CARD_TAG 51 + KEYWORD_TEXT 1)
> `_query_card_tag.py` → 51 cards

## 机制

LETTUCE_REFRESH（"刷新"）是炉石佣兵战纪（Mercenaries）模式的关键词机制。从名称和 dbf 数据推断：具有"刷新"能力的佣兵技能在使用后可以刷新（重置冷却或恢复使用次数），类似于标准模式中的某些可重复使用机制。

dbf 数据显示 51 张卡牌在 CARD_TAG 中配置了此 tag（全部 value=1，布尔型关键词），51 条全部为 isReferenceTag（100%），无一为 isPowerKeywordTag——说明此 tag 始终通过引用关联获得。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_REFRESH_MERC`（带 `_MERC` 后缀确认为佣兵模式专属），tooltip 初始化顺序 116000。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用。刷新逻辑由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：859）

```csharp
LETTUCE_REFRESH = 2312,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 51 | 全部 value=1（布尔型关键词）；51 条全部为 isReferenceTag（100%），0 条 isPowerKeywordTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_REFRESH_MERC`，本地化文本键 `GLOBAL_KEYWORD_REFRESH_MERC_TEXT` |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_HORDE | 2280 | GAME_TAG.cs 中枚举定义附近的佣兵模式 tag |
| LETTUCE_ALLIANCE | 2279 | 同族——佣兵模式阵营 tag，枚举定义在附近 |
