# BACON_REDUCE_BUY_COST (2438)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_REDUCE_BUY_COST 是酒馆战棋中用于降低随从购买费用的折扣 tag。它可与 `BACON_OVERRIDE_BG_COST`（费用覆盖值）独立或配合使用，最终购买费用 = `OVERRIDE_BG_COST（或默认 3）- REDUCE_BUY_COST`（结果不低于 0）。即使没有 OVERRIDE_BG_COST（费用为默认 3），REDUCE_BUY_COST 仍独立生效。

客户端在多处使用此 tag：
1. **费用显示计算**（`Actor.cs`）：在战棋模式下，实体费用先由 OVERRIDE_BG_COST 覆盖（默认 3），再减去此 tag 的值得到最终显示费用。
2. **费用隐藏判断**（`Actor.cs`）：实体持有此 tag 或 OVERRIDE_BG_COST 时，标准费用 UI 可能被隐藏（触发覆盖费用显示模式）。
3. **金币图标控制**（`Actor.cs`）：与 OVERRIDE_BG_COST 一起控制对手方随从的金币图标显示。
4. **Tag 变更处理**（`Card.cs`）：此 tag 值变化时触发 UI 标签刷新（`goto IL_4F7` 路径）。

写入方未在客户端代码中——推测服务端在特定减费效果触发时写入此 tag。

### 值的来源

值由服务端动态写入，取决于当前对局中的减费效果（英雄技能、任务奖励等）。无 dbf 静态配置。

### 生命周期

对局中随减费效果触发而变化。当减费效果生效时服务端设置此 tag，效果结束时清除（设为 0 或移除）。客户端持续读取以实时更新费用显示。

## 代码引用

### Actor.cs — 费用隐藏判断 `ShouldHideCost()`（行：3570）

```csharp
bool flag2 = flag && entity.IsMinion() && gameEntity != null
    && gameEntity.IsInBattlegroundsShopPhase()
    && entity.HasTag(GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST)
    && entity.GetControllerSide() != Player.Side.FRIENDLY
    && (entity.HasTag(GAME_TAG.BACON_OVERRIDE_BG_COST)
        || entity.HasTag(GAME_TAG.BACON_REDUCE_BUY_COST));
```

在 `ShouldHideCost()` 中，BACON_REDUCE_BUY_COST 与 BACON_OVERRIDE_BG_COST 以 OR 关系出现——只要实体持有两者之一（且满足商店阶段、对手方等条件），就触发覆盖费用显示模式。

### Actor.cs — 费用数值计算（行：3626）

```csharp
if (GameMgr.Get().IsBattlegrounds() && this.m_entity.IsMinion())
{
    num = (this.m_entity.HasTag(GAME_TAG.BACON_OVERRIDE_BG_COST)
        ? this.m_entity.GetTag(GAME_TAG.BACON_OVERRIDE_BG_COST)
        : 3);
    num -= this.m_entity.GetTag(GAME_TAG.BACON_REDUCE_BUY_COST);
    num = ((num < 0) ? 0 : num);
}
```

战棋随从费用计算：基础费用由 OVERRIDE_BG_COST 决定（无则为 3），减去 REDUCE_BUY_COST 得到最终显示费用，不低于 0。注意：即使没有 OVERRIDE_BG_COST（费用为默认 3），REDUCE_BUY_COST 仍然生效——例如费用 3 - 1 = 2。

### Actor.cs — 金币图标可见性（行：4876）

```csharp
bool flag9 = gameEntity != null && !gameEntity.IsInBattlegroundsCombatPhase()
    && this.m_entity != null
    && this.m_entity.HasTag(GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST)
    && (this.m_entity.HasTag(GAME_TAG.BACON_OVERRIDE_BG_COST)
        || this.m_entity.HasTag(GAME_TAG.BACON_REDUCE_BUY_COST));
```

在非战斗阶段的商店 UI 中，对手方随从持有费用覆盖或折扣 tag 时，显示特殊的金币图标以提示费用已被修改。

### Card.cs — tag 变更处理（行：2996）

```csharp
if (tag <= GAME_TAG.BACON_REDUCE_BUY_COST)
{
    if (tag <= GAME_TAG.HERO_POWER_DISABLED)
    {
        if (tag <= GAME_TAG.ELITE)
        {
```

在 Card 的 `OnTagChanged` 回调中，BACON_REDUCE_BUY_COST 作为嵌套条件判断的上界。此 tag 值变化时进入该分支链，最终触发 UI 标签刷新以更新费用显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_OVERRIDE_BG_COST | 2437 | 费用覆盖 tag——最终费用 = OVERRIDE - REDUCE（≥0）。两者共同控制商店中覆盖费用 UI 的显示 |
| BACON_SHOW_OVERRIDEN_MINION_COST | 3973 | 前置条件——只有持有此 tag 时，覆盖费用逻辑才生效 |

## 值语义

**类型**：数值（折扣值）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无折扣，费用 = OVERRIDE_BG_COST（或默认 3） |
| >0 | 从 OVERRIDE_BG_COST（或默认 3）中减去的折扣值 |

## dbf

dbf 无记录——此 tag 为纯运行时 tag，由服务端根据对局中的减费效果动态写入，不在静态数据表中配置。
