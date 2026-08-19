# IMMUNE_WHILE_ATTACKING (373)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag, HasTag], 2 files, 4 call sites
> `_query_dbf_tag.py` -> 35 records (CARD_TAG.json) | `_query_card_tag.py` -> 35 cards

## 机制

IMMUNE_WHILE_ATTACKING 是一个布尔标记 tag，标记随从在攻击时获得免疫（Immune）状态。拥有此 tag 的随从在发起攻击的过程中不受伤害，攻击结束后免疫效果消失。

触发时机：
- **攻击开始时**：`AttackSpellController` 在攻击法术启动阶段读取此 tag（`GetTag()` 值非零即有效），若拥有则激活 Immune 视觉特效（`SpellType.IMMUNE`）
- **攻击法术死亡阶段**：在清理攻击特效时，通过 `HasTag()` 检查——若随从拥有此 tag 且攻击类型为 PROPOSED（提议中/未实际执行），则跳过 Immune 特效的停用，保持视觉效果
- **运行时缓存**：Entity 的 tag 变更处理中监听此 tag 的变化，调用 `SetRealTimeIsImmuneWhileAttacking(change.Value)` 实时更新缓存值

值的来源：dbf 中有 35 条 CARD_TAG 记录（全部值为 1），说明这是卡牌静态属性——35 张卡牌在设计上天然拥有"攻击时免疫"特性。

## 代码引用

### AttackSpellController.cs -- 攻击启动时读取（行：138-142）
```csharp
source.EnableAttacking(true);
if (entity.GetTag(GAME_TAG.IMMUNE_WHILE_ATTACKING) != 0)
{
    source.ActivateActorSpell(SpellType.IMMUNE);
}
```
攻击法术启动时，读取攻击来源实体的 IMMUNE_WHILE_ATTACKING tag 值。若非零，激活 Immune 视觉特效（使随从在攻击动画期间显示免疫光环）。

### AttackSpellController.cs -- 特效死亡状态检查（行：503-513）
```csharp
private void ActivateSpellDeathState(Card source = null)
{
    Card card = source;
    if (card == null)
    {
        card = base.GetSource();
    }
    if (card != null && !card.ShouldShowImmuneVisuals() && (card.GetEntity() == null || !card.GetEntity().HasTag(GAME_TAG.IMMUNE_WHILE_ATTACKING) || this.m_attackType != AttackType.PROPOSED))
    {
        card.GetActor().ActivateSpellDeathState(SpellType.IMMUNE);
    }
}
```
攻击特效清理阶段：当随从没有 IMMUNE_WHILE_ATTACKING tag 时才停用 Immune 特效。若拥有此 tag 且攻击类型为 PROPOSED，则跳过停用——保持免疫视觉。

### Entity.cs -- OnTagChanged handler（行：239-252）
```csharp
else if (tag <= GAME_TAG.POWERED_UP)
{
    if (tag == GAME_TAG.IMMUNE_WHILE_ATTACKING)
    {
        this.SetRealTimeIsImmuneWhileAttacking(change.Value);
        return;
    }
```
Entity 的 tag 变更处理：当 IMMUNE_WHILE_ATTACKING 的值变化时，立即调用 `SetRealTimeIsImmuneWhileAttacking()` 更新运行时缓存。

### Entity.cs -- tag processing loop（行：2906-2912）
```csharp
if (name == GAME_TAG.IMMUNE_WHILE_ATTACKING)
{
    this.SetRealTimeIsImmuneWhileAttacking(tag.Value);
    continue;
}
```
在另一个 tag 处理循环中（批量 tag 更新场景），同样的缓存更新逻辑。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| POWERED_UP | -- | 相邻——在 OnTagChanged 中与 IMMUNE_WHILE_ATTACKING 同属一个 tag 区间分支 |
| IMMUNE | -- | 同类——通用免疫标记，IMMUNE_WHILE_ATTACKING 是攻击时限定版的免疫 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 攻击时不免疫——随从在攻击中正常承受伤害 |
| 1 | 攻击时免疫——随从在攻击动画期间处于免疫状态 |

代码中 `GetTag() != 0` 和非零判断确认布尔语义。dbf 中 35 条记录全部值为 1。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 35 | 全部值为 1；0 isReferenceTag；0 isPowerKeywordTag |

35 张卡牌在 dbf 中被静态赋予"攻击时免疫"属性。
