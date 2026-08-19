# LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE (1698)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag, HasTag）

## 机制

此 tag 是 `LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY`（ID 1697）的互补 tag，用于佣兵战棋模式中指示"所有可见"的技能选中状态。两者的 ID 相邻（1697/1698），在系统中作为平行/互补的技能选择信号。

在 `Entity.GetSelectedLettuceAbilityID()` 中，此 tag 作为 fallback——当实体没有 `SELF_ONLY` tag（或值为 0）时，此 tag 的值被返回为选中的技能 ID。从优先级关系推测，此 tag 可能是"默认"或"通用"的技能选中标记。

在 `Entity.HasSelectedLettuceAbility()` 中，此 tag 与 `SELF_ONLY` 是平行条件（任一存在即可），共同表示"有选中的技能"。

在 `Card.OnTagChanged()` 中，tag ID 1698 与 1697 相邻，通过 `tag - 1697 > 1` 的算术检查共享同一视觉刷新代码路径。

值的来源：dbf 无记录——纯运行时 tag。推测值由服务端在佣兵对局中设置，指向技能实体 ID。

## 代码引用

### Entity.cs — `GetSelectedLettuceAbilityID()`（行：2365 — fallback）

```csharp
int tag = base.GetTag(GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY);
if (tag > 0)
{
    return tag;
}
return base.GetTag(GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE);
```

当 SELF_ONLY 不可用时，fallback 到此 tag 的值。SELF_ONLY 优先级更高。

### Entity.cs — `HasSelectedLettuceAbility()`（行：3709）

```csharp
public bool HasSelectedLettuceAbility()
{
    return base.HasTag(GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE) || base.HasTag(GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY);
}
```

与 SELF_ONLY 平行——任一 tag 存在即表示有选中的技能。

### Card.cs — `OnTagChanged()`（行：3096）

```csharp
else if (tag <= GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE)
{
    if (tag <= GAME_TAG.DISPLAY_CARD_ON_MOUSEOVER)
    {
```

此 tag（1698）在 OnTagChanged 的 if-else 链中作为一个边界值，将 ≤1698 的 tag 变更事件路由到特定的视觉刷新处理路径。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY | 1697 | 互补 tag，ID 相邻。SELF_ONLY 在 `GetSelectedLettuceAbilityID()` 中优先级更高；两者在 `HasSelectedLettuceAbility()` 中平行 |

## 值语义

**类型**：引用（技能实体 ID）

| 值 | 含义 |
|----|------|
| 0（无此 tag） | 无"全可见"选中的技能（可能由 SELF_ONLY 或两者皆无） |
| > 0 | 值为选中的技能实体 ID |

dbf 无记录。此 tag 为纯运行时标记。
