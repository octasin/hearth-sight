# CURRENT_HEROPOWER_DAMAGE_BONUS (395)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 3 files, 6 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证 — HasTag/GetTag 消费代码存在

## 机制

CURRENT_HEROPOWER_DAMAGE_BONUS 是一个数值 tag，存储当前英雄技能（Hero Power）的额外伤害加成量。该 tag 挂载在英雄技能的**控制者（controller）**实体上，对局中运行时由服务端写入，客户端读取用于伤害计算和视觉反馈。

**触发时机与作用对象**：当英雄技能将要造成伤害时，`Entity.cs` 的伤害计算逻辑读取该 tag 的值作为基础加成量（行 2703）。如果卡牌使用了 `SpellDamageOnlyCardTextBuilder`（一种将法术伤害同时应用于英雄技能的文本构建器），则在此基础上叠加法术伤害（spellpower）。

**视觉反馈**：在 `Card.cs`（行 3819）和 `Player.cs`（行 1161/1168）中，客户端通过 `HasTag` 检查该 tag 是否为真（任何非零值均视为"有加成"），并结合 `IsHeroPowerAffectedByBonusDamage()` 判断来控制英雄技能卡牌上的 `SpellType.CURRENT_HEROPOWER_DAMAGE_BONUS` 法术特效的出生/死亡动画状态。注意 `HasTag`（布尔判断）与 `Entity.cs` 中的 `GetTag`（取具体数值）读取方式不同——前者用于视觉开关，后者用于精确伤害计算。当 tag 值从有变无或反之，`OnTagChanged` 回调触发对应特效切换。

写入方未在客户端代码中；推测值由服务端根据光环（aura）或英雄技能强化效果计算并推送。

### 值的来源

服务端运行时计算。客户端仅读取（GetTag/HasTag），未发现 SetTag 调用。

### 生命周期

对局中动态变化——服务端在英雄技能伤害加成效果生效/失效时更新该值，客户端通过 `OnTagChanged` 回调（Player.cs 行 1083 和 1637 均为 OnTagChanged 的 if-else 分支）响应变化以刷新视觉特效。

## 代码引用

### Entity.cs — 伤害加成计算（行：2701-2714）
```csharp
if (base.IsHeroPower())
{
    int num2 = controllerForDamageOrHealingBonus.GetTag(GAME_TAG.CURRENT_HEROPOWER_DAMAGE_BONUS);
    if (this.GetCardTextBuilder() is SpellDamageOnlyCardTextBuilder)
    {
        int num3 = controllerForDamageOrHealingBonus.TotalSpellpower(this, base.GetSpellSchool());
        if (base.HasTag(GAME_TAG.RECEIVES_DOUBLE_SPELLDAMAGE_BONUS))
        {
            num3 *= 2;
        }
        num2 += num3;
    }
    return num2;
}
```
英雄技能伤害计算入口。先通过 `GetTag` 取本 tag 的值作为基础加成量；若使用特殊文本构建器，再将法术伤害叠加。

### Card.cs — 特效状态切换（行：3819-3824）
```csharp
if (controller.HasTag(GAME_TAG.CURRENT_HEROPOWER_DAMAGE_BONUS) && controller.IsHeroPowerAffectedByBonusDamage())
{
    this.m_actor.ActivateSpellBirthState(SpellType.CURRENT_HEROPOWER_DAMAGE_BONUS);
    return;
}
this.m_actor.ActivateSpellDeathState(SpellType.CURRENT_HEROPOWER_DAMAGE_BONUS);
```
当控制者有该 tag 且英雄技能受加成伤害影响时，激活出生法术特效；否则激活死亡法术特效。

### Player.cs — `OnTagChanged()` 分支（行：1083）- 友方玩家 tag 变化
```csharp
GAME_TAG tag = (GAME_TAG)change.tag;
if (tag <= GAME_TAG.OVERRIDE_EMOTE_5)
{
    if (tag <= GAME_TAG.CURRENT_HEROPOWER_DAMAGE_BONUS)
    {
        // ... other tag branches ...
    }
}
```
该行是 `OnFriendlyPlayerTagChanged()` 中按 tag 数值区间分派的 if-else 级联树入口。`CURRENT_HEROPOWER_DAMAGE_BONUS` (395) 的枚举值落在 `<= OVERRIDE_EMOTE_5` 且 `<= CURRENT_HEROPOWER_DAMAGE_BONUS` 的区间内，控制流经过此分支后到达下文行 1161 的具体处理逻辑。

### Player.cs — 友方玩家侧特效切换（行：1161-1171）
```csharp
if (tag != GAME_TAG.CURRENT_HEROPOWER_DAMAGE_BONUS)
{
    return;
}
if (this.IsHeroPowerAffectedByBonusDamage())
{
    Card heroPowerCard2 = this.GetHeroPowerCard();
    this.ToggleActorSpellOnCard(heroPowerCard2, change, SpellType.CURRENT_HEROPOWER_DAMAGE_BONUS);
    return;
}
return;
```
`OnTagChanged` 中处理 `CURRENT_HEROPOWER_DAMAGE_BONUS` 的逻辑：如果英雄技能受加成伤害影响，在英雄技能卡牌上切换对应法术特效的出生/死亡状态。

### Player.cs — `OnTagChanged()` 分支（行：1637）- 敌方玩家 tag 变化
```csharp
else if (tag <= GAME_TAG.CURRENT_HEROPOWER_DAMAGE_BONUS)
{
    if (tag != GAME_TAG.OVERLOAD_LOCKED)
    {
        if (tag != GAME_TAG.CURRENT_HEROPOWER_DAMAGE_BONUS)
        {
            return;
        }
        goto IL_3E0;
    }
    // ...
}
```
该行出现于 `OnOpposingPlayerTagChanged()` 的分支树中。敌方玩家侧处理逻辑通过 `goto IL_3E0` 跳转到与友方相同的 `ToggleActorSpellOnCard` 特效切换代码路径（上文行 1168 附近的逻辑）。编译后的 IL 跳转目标未在此代码块中展示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| RECEIVES_DOUBLE_SPELLDAMAGE_BONUS | 192 | Entity.cs 中与 CURRENT_HEROPOWER_DAMAGE_BONUS 相邻，伤害计算时条件性翻倍法术伤害 |
| STEADY_SHOT_CAN_TARGET | 384 | Card.cs/Player.cs 中与 CURRENT_HEROPOWER_DAMAGE_BONUS 相邻的英雄技能视觉特效 tag |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无英雄技能伤害加成 |
| > 0 | 英雄技能额外伤害量 |

dbf 无记录——纯运行时 tag，值由服务端根据游戏状态计算。
