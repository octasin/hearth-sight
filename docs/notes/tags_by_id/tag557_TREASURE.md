# TREASURE (557)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 标记卡牌为"宝藏"（Treasure）——地下城冒险模式中可选的强力卡牌。客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用，具体行为由服务端控制。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：645）

```csharp
// Token: 0x04010AB9 RID: 68281
TREASURE = 557,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EMPOWERED_TREASURE | 646 | 命名模式关联——强化宝藏变体 |
| TREASURE_DEFINTIONAL_ATTACK | 558 | GAME_TAG.cs 中紧随 TREASURE (557) 的相邻枚举项 |
| TREASURE_DEFINTIONAL_COST | 559 | 同上，TREASURE 同族枚举项 |
| TREASURE_DEFINTIONAL_HEALTH | 560 | 同上，TREASURE 同族枚举项 |
