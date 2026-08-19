# LETTUCE_NODE_TYPE (1808)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

标识佣兵战纪（Mercenaries）副本中当前节点的类型。值为 `LettuceMapNodeType` dbf 表的记录 ID，用于查询节点的具体属性（如是否为最终 Boss）。

客户端在佣兵副本开始时读取此 tag，调用 `GameUtils.IsFinalBossNodeType()` 判断当前节点是否为最终 Boss，从而决定是否启用特殊的视觉随机化效果。

dbf 无 CARD_TAG 记录——此 tag 的值不是在卡牌配置中静态指定的，而是由服务端在进入副本节点时动态设置。

### 值的来源

服务端根据当前副本进度动态设置，值为 `LettuceMapNodeType` dbf 表中的记录 ID。写入方未在客户端代码中。

### 生命周期

副本开始时由服务端写入，客户端读取后调用 dbf 查询节点属性。对局中不变——节点类型在进入副本时已确定。

## 代码引用

### LettuceMissionEntity.cs — 副本准备阶段（行：478-490）

```csharp
MercenariesBoard mercenariesBoard = Board.Get() as MercenariesBoard;
if (mercenariesBoard != null)
{
    int tag2 = base.GetTag(GAME_TAG.GAME_SEED);
    bool isFinalBoss = GameUtils.IsFinalBossNodeType(base.GetTag(GAME_TAG.LETTUCE_NODE_TYPE));
    bool allowLightingChanges = true;
    int tag3 = base.GetTag(GAME_TAG.LETTUCE_CURRENT_BOUNTY_ID);
    LettuceBountyDbfRecord record = GameDbf.LettuceBounty.GetRecord(tag3);
    if (record != null && record.BountySetRecord != null && record.BountySetRecord.IsTutorial)
    {
        allowLightingChanges = false;
    }
    mercenariesBoard.RandomizeVisuals(isFinalBoss, allowLightingChanges, tag2);
}
```

读取 `LETTUCE_NODE_TYPE` 的值，通过 `GameUtils.IsFinalBossNodeType()` 判断是否为最终 Boss 节点。该判断结果传入 `RandomizeVisuals` 控制佣兵棋盘的环境光照随机化。

### GameUtils.cs — `IsFinalBossNodeType()`（行：3427-3431）

```csharp
public static bool IsFinalBossNodeType(int nodeTypeId)
{
    LettuceMapNodeTypeDbfRecord record = GameDbf.LettuceMapNodeType.GetRecord(nodeTypeId);
    return record != null && record.BossType == LettuceMapNodeType.LettuceMapBossType.FINAL_BOSS;
}
```

通过 dbf 查询节点类型记录，检查其 `BossType` 字段是否为 `FINAL_BOSS`。

### GAME_TAG.cs — 枚举定义（行：2079）

```csharp
LETTUCE_NODE_TYPE = 1808,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_CURRENT_BOUNTY_ID | 2120 | 同代码块使用：用于判断是否为教程副本，控制是否允许光照变化 |
| GAME_SEED | 2042 | 同代码块使用：传入 RandomizeVisuals 作为随机种子 |

## 值语义

**类型**：数值（dbf 记录 ID 引用）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无节点类型——非佣兵模式或未进入节点 |
| LettuceMapNodeType 记录 ID | 对应当前节点类型，其 BossType 字段决定节点类别——FINAL_BOSS（最终 Boss）触发特殊视觉处理，其他类型（普通战斗、精英、商店等）使用标准视觉 |
