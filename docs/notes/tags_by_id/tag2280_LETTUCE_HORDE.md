# LETTUCE_HORDE (2280)

> **Tier 2** | `_query_tag_index.py` → 无客户端代码 | `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT)
> `_query_card_tag.py` → 0 cards

## 机制

LETTUCE_HORDE（"部落"）是炉石佣兵战纪（Mercenaries）模式中标记佣兵阵营的 tag。从名称推断：具有此 tag 的佣兵属于"部落"阵营——在佣兵模式中，阵营可能与属性克制、协同效果或特定任务相关。

dbf 数据显示此 tag 仅有一条 KEYWORD_TEXT 记录（文本键 `GLOBAL_KEYWORD_HORDE`），无任何 CARD_TAG 记录——说明 LETTUCE_HORDE 不在任何卡牌的 CARD_TAG 中直接配置，阵营归属可能由服务端在运行时根据佣兵属性动态设定。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag/HasCardTag 调用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：857）

```csharp
LETTUCE_HORDE,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_HORDE`，本地化文本键 `GLOBAL_KEYWORD_HORDE_TEXT`，备注 "Horde"，tooltip 初始化顺序 115000 |
| CARD_TAG | 0 | 此 tag 不在任何卡牌的 CARD_TAG 中 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_ALLIANCE | 2279 | GAME_TAG.cs 中紧邻的佣兵阵营枚举定义——联盟阵营（Alliance 对 Horde） |
| LETTUCE_ELVES | 2322 | 同族——佣兵模式阵营 tag，枚举定义在附近 |
