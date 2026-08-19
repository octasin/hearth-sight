# ONE_SIDED_GHOSTLY (648)

> **三无 tag**：`_query_tag_index.py` → 无客户端消费代码 | `_query_dbf_tag.py` → 0 条记录

## 机制

从名称推断，此 tag 为"单向鬼灵"标记。GHOSTLY（鬼灵）是炉石中的一种状态——实体被标记为鬼灵后，离开战场时不触发死亡结算（不进入墓地、不能被复活）。ONE_SIDED_GHOSTLY 推测是鬼灵的子类型：只有一方玩家感知到鬼灵效果，另一方看到的仍是正常状态——这常用于佣兵模式中，对对手来说临时单位是鬼灵的（无法互动），但对己方来说是普通单位。

客户端 4093 个 .cs 文件中无对 `GAME_TAG.ONE_SIDED_GHOSTLY` 的 HasTag/GetTag/SetTag 调用。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：657）

```csharp
// Token: 0x04010ABE RID: 68286
ONE_SIDED_GHOSTLY = 648,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| GHOSTLY | 785 | 命名模式关联——GHOSTLY 是标准的双向鬼灵，ONE_SIDED_GHOSTLY 是其单向变体 |
| OPPONENT_SIDE_GHOSTLY | 1609 | 命名模式关联——另一个单向鬼灵变体，推测分别对应"己方侧"和"对手侧"的感知差异 |
