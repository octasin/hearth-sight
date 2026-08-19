# LETTUCE_ELVES (2322)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 2 条记录 (CARD_TAG 1 + KEYWORD_TEXT 1)
> `_query_card_tag.py` → 1 card

## 机制

LETTUCE_ELVES（"精灵"）是炉石佣兵战纪（Mercenaries）模式中标记佣兵阵营的 tag。从名称推断：具有此 tag 的佣兵属于"精灵"阵营——与 LETTUCE_HORDE（部落）、LETTUCE_ALLIANCE（联盟）等同类，用于划分佣兵的派系归属。阵营可能在佣兵模式的属性克制或协同效果中发挥作用。

dbf 数据显示仅 1 张卡牌在 CARD_TAG 中配置了此 tag（value=1，isReferenceTag），KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_ELVES_MERC`（带 `_MERC` 后缀确认为佣兵模式专属）。极少的 CARD_TAG 记录说明阵营归属可能不由静态 CARD_TAG 配置，而是由服务端根据佣兵属性在运行时动态设定。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：861）

```csharp
LETTUCE_ELVES = 2322,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | value=1，isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_ELVES_MERC`，本地化文本键 `GLOBAL_KEYWORD_ELVES_MERC_TEXT`，备注 "Elves"，tooltip 初始化顺序 117000 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_HORDE | 2280 | 同族——佣兵模式阵营 tag（部落），GAME_TAG.cs 中枚举定义在附近 |
| LETTUCE_ALLIANCE | 2279 | 同族——佣兵模式阵营 tag（联盟），GAME_TAG.cs 中枚举定义在附近 |
