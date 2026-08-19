# LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY (1697)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag, HasTag）

## 机制

此 tag 用于佣兵战棋（Lettuce/Mercenaries）模式，控制佣兵技能面板（Ability Tile）的视觉显示策略。它与 `LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE`（ID 1698）形成互补，两者共同决定一个佣兵实体的技能磁贴的可见性和选中状态。

在 `Entity.GetSelectedLettuceAbilityID()` 中，如果实体有此 tag 且值 > 0，则直接返回该值（解释为当前选中的技能实体 ID）。如果没有此 tag 或值为 0，则 fallback 到 `LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE` 的值——意味着 "ALL_VISIBLE" tag 是默认的全显示模式下的技能选择来源，而此 tag 提供了一种替代的技能选择来源。

在 `Entity.HasSelectedLettuceAbility()` 中，只要实体有此 tag **或** 有 `LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE` tag，就认为有选中的技能。这表明两个 tag 在语义上是平行可替代的——都表示"有选中的技能要显示"。

在 `Card.OnTagChanged()` 的 tag 变更处理中，`tag - GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY > 1` 的检查利用了此 tag（1697）与相邻 tag `LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE`（1698）的 ID 差值：当变更的 tag ID 为 1697 或 1698 时（差值 ≤ 1），不跳过，继续执行视觉刷新逻辑；当 tag ID ≥ 1699 时（差值 > 1），跳转到 IL_A24 标签。这使得两个相邻 tag 共享同一段视觉刷新代码路径。

值的来源：dbf 无记录——这是一个纯运行时 tag。推测值由服务端在佣兵对局的技能选择阶段设置，指向具体的技能实体 ID。index 无 SetTag 引用，客户端只读取。

## 代码引用

### Entity.cs — `GetSelectedLettuceAbilityID()`（行：2360）

```csharp
int tag = base.GetTag(GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY);
if (tag > 0)
{
    return tag;
}
return base.GetTag(GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE);
```

GetTag 读取此 tag 的值。如果 > 0，直接返回（作为选中的技能 ID）；否则 fallback 到 `LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE` 的值。此方法决定了"当前选中了哪个佣兵技能"。

### Entity.cs — `HasSelectedLettuceAbility()`（行：3709）

```csharp
public bool HasSelectedLettuceAbility()
{
    return base.HasTag(GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE) || base.HasTag(GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY);
}
```

HasTag 检查——两个 tag 任一存在即返回 true。两者是"有选中技能"的平行信号，具体选中哪个技能由上面的 GetTag 分支决定。

### Card.cs — `OnTagChanged()` 中的视觉刷新（行：3126）

```csharp
if (tag != GAME_TAG.LETTUCE_IS_COMBAT_ACTION_TAKEN && tag - GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY > 1)
{
    goto IL_A24;
}
```

此引用利用 tag ID 的数值关系：`LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY` = 1697，`LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE` = 1698。`tag - 1697 > 1` 即 `tag > 1698`，意味着当 tag 为 1697 或 1698 时不跳过（执行视觉刷新），tag ≥ 1699 时跳转到 IL_A24（跳过后续处理）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE | 1698 | 互补 tag，ID 相邻（1697/1698）。在 `GetSelectedLettuceAbilityID()` 中作为 fallback；在 `HasSelectedLettuceAbility()` 中与此 tag 平行；在 `OnTagChanged()` 中通过 ID 差值共享同一视觉刷新路径 |

## 值语义

**类型**：引用（技能实体 ID）

| 值 | 含义 |
|----|------|
| 0（无此 tag） | 无自我限制的技能选中，fallback 到 ALL_VISIBLE 的值 |
| > 0 | 值为选中的技能实体 ID，仅显示该技能 |

dbf 无记录。此 tag 为纯运行时标记，推测值由服务端在佣兵对局中动态设置。
