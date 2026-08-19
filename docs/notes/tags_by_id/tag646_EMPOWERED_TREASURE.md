# EMPOWERED_TREASURE (646)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 标记宝藏卡牌为"强化宝藏"（Empowered Treasure）。在炉石的 Duels 对决模式中，宝藏卡牌可能通过特定机制升级为强化版本——EMPOWERED_TREASURE 推测用于标记这些升级后的宝藏。

客户端 4093 个 .cs 文件中无 HasTag/GetTag/SetTag 调用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：655）

```csharp
// Token: 0x04010ABD RID: 68285
EMPOWERED_TREASURE = 646,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TREASURE | 557 | 命名模式关联——EMPOWERED_TREASURE 是 TREASURE 的强化变体，推测两者在 Duels 对决模式的宝藏系统中配合使用 |
