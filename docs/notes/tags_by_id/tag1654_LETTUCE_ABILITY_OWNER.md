# LETTUCE_ABILITY_OWNER (1654)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

存储佣兵战纪（Lettuce/Mercenaries）中技能所属的佣兵实体 ID，用于查找发起该技能的佣兵。

`Entity.cs` 的 `GetLettuceAbilityOwner()` 方法读取此 tag 的整数值作为 entity ID，通过 `GameState.Get().GetEntity()` 查找对应的佣兵实体。这允许技能实体反向引用其拥有者佣兵。

`Entity.cs` 的 OnTagChanged 处理链中引用了此 tag（行 961），但在当前版本中该分支直接 fall through，不执行任何操作——仅作为 tag 变更处理流程中的枚举存在。

### 值的来源

此 tag 无 dbf 记录。推测由服务端在佣兵使用技能时动态设置，值指向发起技能的佣兵 entity ID。写入方未在客户端代码中。

### 生命周期

推测在技能激活时设置，指向技能所属佣兵。客户端仅读取。

## 代码引用

### Entity.cs — `GetLettuceAbilityOwner()`（行：3689-3692）

```csharp
public global::Entity GetLettuceAbilityOwner()
{
    return GameState.Get().GetEntity(base.GetTag(GAME_TAG.LETTUCE_ABILITY_OWNER));
}
```

读取 LETTUCE_ABILITY_OWNER 值作为 entity ID，查找对应的佣兵实体。

### Entity.cs — OnTagChanged 处理链（行：961）

```csharp
else if (tag != GAME_TAG.LETTUCE_ABILITY_OWNER)
{
    if (tag != GAME_TAG.LETTUCE_SELECTED_ABILITY_QUEUE_ORDER)
    {
        if (tag != GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED)
        {
            return;
        }
    }
}
```

LETTUCE_ABILITY_OWNER 出现在 OnTagChanged 枚举链中，但在当前实现中不执行具体操作。

### GAME_TAG.cs — 枚举定义（行：2030）

```csharp
LETTUCE_ABILITY_OWNER = 1654,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_CONTROLLER | 1653 | 同属佣兵模式系列——Entity.cs OnTagChanged 中与 LETTUCE_ABILITY_OWNER 相邻处理 |
| LETTUCE_SELECTED_ABILITY_QUEUE_ORDER | 1656 | Entity.cs OnTagChanged 中与 LETTUCE_ABILITY_OWNER 同一分支链 |

## 值语义

**类型**：数值（entity ID 引用）

| 值 | 含义 |
|----|------|
| 正整数 | 指向拥有该技能的佣兵 entity ID |
| 0 / 未设置 | 无关联佣兵 |

dbf 无记录——推测为对局中服务端动态设置。
