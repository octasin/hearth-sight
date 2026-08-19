# HEAVILY_ARMORED (421)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

HEAVILY_ARMORED 是一个随从/英雄的状态效果 tag。客户端有三处消费代码，共同揭示其两个核心作用：

1. **伤害上限**：在 `InputManager.ShowSkull()` 中，如果目标实体具有 HEAVILY_ARMORED，攻击预览的伤害值被上限为 1（`Mathf.Min(num, 1)`）。这是攻击预览 UI 层面的计算——实际的伤害减免逻辑在服务端执行，客户端仅负责显示正确的预览数字。

2. **视觉状态标记**：在 `Actor.IsEntityStateBadForHeroDiamondVisuals()` 中，HEAVILY_ARMORED 与其他状态效果（激怒、圣盾、潜行、冻结等）并列检查。该方法虽以"HeroDiamondVisuals"命名，但实际检查的是 `this.m_entity`（Actor 绑定的实体），因此无论英雄还是随从，只要有重甲等状态效果，其钻石卡牌边框视觉效果都会被抑制。在 `Hero_06ah_EyeScalar.HasValidStatusEffect()` 中，特定英雄皮肤通过检查英雄实体是否具有重甲等状态效果来决定是否播放对应的视觉特效动画。

写入方未在客户端代码中。值来源推测由服务端 power 脚本控制（类似于圣盾、潜行等状态效果）。

## 代码引用

### InputManager.cs — `ShowSkull()`（行：4546-4552）

```csharp
private void ShowSkull(Entity entity1, Entity entity2, Card card)
{
    int num = entity1.GetRealTimeAttack();
    if (entity2.HasTag(GAME_TAG.HEAVILY_ARMORED))
    {
        num = Mathf.Min(num, 1);
    }
    if (entity2.CanBeDamagedRealTime() && (entity2.WouldAnAttackZeroHealth(num) || (this.EntityIsPoisonousForSkullPreview(entity1) && entity2.IsMinion())))
    {
        if (this.EntityIsPoisonousForSkullPreview(entity1))
        {
            DamageSplatSpell damageSplatSpell = card.ActivateActorSpell(SpellType.DAMAGE) as DamageSplatSpell;
```

攻击预览 UI（骷髅头标记）在计算预期伤害时，若防御方有 HEAVILY_ARMORED tag，将伤害上限设为 1。这是客户端对"重甲"伤害减免的视觉反馈实现。

### Actor.cs — `IsEntityStateBadForHeroDiamondVisuals()`（行：1645-1669）

```csharp
public bool IsEntityStateBadForHeroDiamondVisuals()
{
    if (GameState.Get() != null && !GameState.Get().AllowDiamondCards())
    {
        return true;
    }
    if (this.m_missingcard)
    {
        return true;
    }
    this.GetEntity();
    if (this.m_entity == null)
    {
        CustomFrameDiamondPrefab diamondFramePrefab = this.m_customFrameController.GetDiamondFramePrefab();
        return diamondFramePrefab != null && diamondFramePrefab.m_loading;
    }
    bool flag = this.m_entity.HasTag(GAME_TAG.ENRAGED);
    bool flag2 = this.m_entity.HasTag(GAME_TAG.IS_VAMPIRE);
    bool flag3 = this.m_entity.HasTag(GAME_TAG.HEAVILY_ARMORED);
    bool flag4 = this.m_entity.HasTag(GAME_TAG.IMMUNE);
    bool flag5 = this.m_entity.HasTag(GAME_TAG.ELUSIVE);
    bool flag6 = this.m_entity.HasTag(GAME_TAG.DIVINE_SHIELD);
    bool flag7 = this.m_entity.HasTag(GAME_TAG.STEALTH);
    bool flag8 = this.m_entity.HasTag(GAME_TAG.FROZEN);
    bool flag9 = this.m_entity.HasTag(GAME_TAG.SHADOWFORM);
```

HEAVILY_ARMORED 与其他 10 余种状态效果并列，作为影响英雄钻石边框视觉效果的条件之一。当实体具有此 tag 时，钻石视觉效果被标记为"不良状态"，可能显示替代视觉效果。

### Hero_06ah_EyeScalar.cs — `HasValidStatusEffect()`（行：80-82）

```csharp
private bool HasValidStatusEffect()
{
    return this.m_heroEntity != null && (this.m_heroEntity.IsFrozen() || this.m_heroEntity.IsImmune() || this.m_heroEntity.HasDivineShield() || this.m_heroEntity.IsStealthed() || this.m_heroEntity.IsEnraged() || !this.m_heroEntity.CanBeTargetedBySpells() || !this.m_heroEntity.CanBeTargetedByHeroPowers() || this.m_heroEntity.HasTag(GAME_TAG.HEAVILY_ARMORED) || this.m_heroEntity.HasTag(GAME_TAG.UNTOUCHABLE));
}
```

特定英雄皮肤（06ah Eye Scalar）检查英雄实体是否具有任何"有效状态效果"，HEAVILY_ARMORED 是其中之一。如果有任何状态效果活跃，皮肤会显示对应的视觉特效动画。

### GAME_TAG.cs — 枚举定义（行：1253）

```csharp
HEAVILY_ARMORED,
```

注：HEAVILY_ARMORED 在 GAME_TAG.cs 中未显式写 `= 421`，其值为隐式枚举序号 421（由 C# 枚举顺序自动分配）。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无重甲效果 |
| 1 | 具有重甲效果——受到的伤害上限为 1 |

客户端三处消费代码均使用 `HasTag()` 检查（只关心 tag 是否存在，不读具体值），因此可以确定这是一个布尔标记。dbf 无记录，值完全由运行时控制。

## dbf 数据

dbf 无记录——纯运行时 tag，不由卡牌静态配置。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DIVINE_SHIELD | 194 | 同组状态效果，均在 `IsEntityStateBadForHeroDiamondVisuals()` 中并列 |
| IMMUNE | 240 | 同组状态效果，均在伤害预览和视觉检查中并列 |
| STEALTH | 190 | 同组状态效果 |
| FROZEN | 260 | 同组状态效果 |
| ENRAGED | 213 | 同组状态效果 |
