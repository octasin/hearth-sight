# LIFESTEAL_DAMAGES_OPPOSING_HERO (1675)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag）

## 机制

此 tag 标记一个玩家角色（Player），使其吸血（Lifesteal）效果改为对**对手英雄**造成伤害，而非治疗己方英雄。这是一个控制器级别的标记——作用于玩家实体而非具体卡牌。

在吸血法术的视觉特效处理中（`LifestealAuxiliarySpell.AttachPowerTaskList`），系统检查当前玩家的 controller 是否有此 tag。如果有，则将目标实体设为对手英雄；如果没有，则目标实体设为己方英雄。然后匹配 PowerTaskList 中的 HEALING/DAMAGE 元数据事件是否作用于该目标实体，以决定是否触发吸血特效。

在手牌显示中（`ZoneHand`），此 tag 与 `HEALING_DOES_DAMAGE` 共享同一视觉提示逻辑：当玩家持有此 tag 且手牌中的卡牌满足 `CanPlayLifestealDoesDamageHint()` 条件时（该方法的实现不在本 tag 的 index 覆盖范围内），显示 `HEALING_DOES_DAMAGE_HINT_BURST` 法术特效。

与 `HEALING_DOES_DAMAGE`（tag 326）的区别：`HEALING_DOES_DAMAGE` 将治疗**转换**为伤害（改变效果类型），而此 tag 切换吸血的目标对象（己方英雄变为对手英雄）——两者虽然共享同一视觉提示，但控制的逻辑层面不同。

**写入方未在客户端代码中找到。** index 仅返回 HasTag 调用点，无 SetTag 引用。推测此 tag 由服务端在运行时设置，但具体触发条件（什么卡牌效果或英雄能力设置此 tag）在客户端代码中不可得。

## 代码引用

### LifestealAuxiliarySpell.cs — `AttachPowerTaskList()`（行：50）

```csharp
global::Entity entity2 = null;
if (controller.HasTag(GAME_TAG.LIFESTEAL_DAMAGES_OPPOSING_HERO))
{
    global::Player firstOpponentPlayer = GameState.Get().GetFirstOpponentPlayer(controller);
    if (firstOpponentPlayer != null)
    {
        entity2 = firstOpponentPlayer.GetHero();
    }
    if (entity2 == null)
    {
        Log.Gameplay.PrintError("{0}.AttachPowerTaskList(): Opposing entity's controller has no hero.", new object[]
        {
            this
        });
        return false;
    }
}
else
{
    entity2 = controller.GetHero();
    // ...
}
```

HasTag 检查决定吸血特效目标是己方英雄还是对手英雄。此代码决定了 `LifestealAuxiliarySpell` 中后续 HEALING/DAMAGE 元数据事件的目标匹配对象。

### ZoneHand.cs — 手牌法术提示（行：1303）

```csharp
if ((controller.HasTag(GAME_TAG.HEALING_DOES_DAMAGE) && card.CanPlayHealingDoesDamageHint()) || (controller.HasTag(GAME_TAG.LIFESTEAL_DAMAGES_OPPOSING_HERO) && card.CanPlayLifestealDoesDamageHint()))
{
    Spell actorSpell = card.GetActorSpell(SpellType.HEALING_DOES_DAMAGE_HINT_BURST, true);
    if (actorSpell != null)
    {
        actorSpell.Reactivate();
    }
}
```

在手牌中，当 controller 有此 tag 且当前卡牌满足 `CanPlayLifestealDoesDamageHint()` 条件时，激活 HEALING_DOES_DAMAGE_HINT_BURST 视觉特效。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HEALING_DOES_DAMAGE | 326 | 同一视觉提示逻辑分支，共享 HEALING_DOES_DAMAGE_HINT_BURST 特效。两者控制不同层面：HEALING_DOES_DAMAGE 将治疗转换为伤害（效果类型变更），LIFESTEAL_DAMAGES_OPPOSING_HERO 切换目标对象（己方→对手） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0（无此 tag） | 吸血效果按默认逻辑：治疗己方英雄 |
| 1（有此 tag） | 吸血效果改为对对手英雄造成伤害 |
