# EXHAUSTED (43)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag, SetTag], 8 files, 15 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

EXHAUSTED 是一个布尔 tag，标记实体是否已在当前回合被"使用"过。最常见的场景是英雄技能——使用后设置为 1（已耗尽），回合取消时重置为 0。地标（Location）有特殊的两段冷却机制，结合 LOCATION_ACTION_COOLDOWN 实现"第一次点击开启、第二次点击关闭"的行为。

客户端有完整的读写权限：`SetTag` 用于标记耗尽/取消耗尽，`HasTag`/`GetTag` 用于判断是否可用，以及在视觉上区分已耗尽和未耗尽状态。

### 值的来源

客户端 InputManager 在使用英雄技能或游戏模式按钮后写入 1；在取消选项或拒绝时写入 0。酒馆战棋伙伴也会写入 0（`entity5.SetTagAndHandleChange(GAME_TAG.EXHAUSTED, 0)`）来重置。服务端控制初始状态。

### 生命周期

- **写入**：InputManager（点击英雄技能→设为 1；取消/拒绝→设为 0）、ChoiceCardMgr（取消子选项→设为 0）、Entity（伙伴激活→设为 0）、TeammateHeroViewer（设置队友数据→强制设为 1）
- **读取**：Card（判断英雄技能是否被禁用+耗尽来决定视觉表现）、EntityBase（`IsExhausted()` 封装，以及 `GetLocationCooldown()` 中的地标冷却计算）、GameUtils（处理 power task 时跳过 DAMAGE/EXHAUSTED tag change）、TeammateViewer（判断是否显示硬币法力宝石）
- **变化**：在一个回合内可从 0 ↔ 1 多次变化（使用→耗尽，取消→恢复）
- **持久性**：通常回合结束时由服务端清零；特殊情况下（如 HEROPOWER_UNLIMITED_USES）不设 1

## 代码引用

### Card.cs — `HandleHeroPowerDisabledTagChanged()`（行：2966-2986）

```csharp
public void HandleHeroPowerDisabledTagChanged(TagDelta change)
{
    if (!this.m_entity.IsHeroPower())
    {
        return;
    }
    if (this.m_entity.HasTag(GAME_TAG.EXHAUSTED))
    {
        change.newValue = 1;
    }
    if (change.newValue == change.oldValue)
    {
        return;
    }
    if (GameState.Get().IsTurnStartManagerActive() && this.m_entity.IsControlledByFriendlySidePlayer())
    {
        TurnStartManager.Get().NotifyOfExhaustedChange(this, change);
        return;
    }
    this.ShowExhaustedChange(change.newValue);
}
```

当英雄技能被禁用（HERO_POWER_DISABLED）时，检查 EXHAUSTED 来决定视觉表现：如果已耗尽，将 HERO_POWER_DISABLED 的变化值强制设为 1 以确保 UI 正确显示禁用+耗尽状态。通过 `TurnStartManager` 或直接 `ShowExhaustedChange()` 更新视觉。

### Card.cs — `OnTagChanged()` EXHAUSTED 分支（行：2989-3026）

```csharp
public void OnTagChanged(TagDelta change, bool fromShowEntity)
{
    if (TagVisualConfiguration.Get() != null)
    {
        TagVisualConfiguration.Get().ProcessTagChange((GAME_TAG)change.tag, this, fromShowEntity, change);
    }
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.BACON_REDUCE_BUY_COST)
    {
        if (tag <= GAME_TAG.HERO_POWER_DISABLED)
        {
            if (tag <= GAME_TAG.ELITE)
            {
                if (tag <= GAME_TAG.TRIGGER_VISUAL)
                {
                    // ...
                }
                else if (tag != GAME_TAG.EXHAUSTED)
                {
                    if (tag != GAME_TAG.ELITE)
                    {
                        goto IL_A24;
                    }
                    // ... ELITE handling
                }
```

Card.OnTagChanged 的超长 switch 结构中（数千行），EXHAUSTED 是一个被单独检查的 tag——位于 TAG_SCRIPT_DATA_NUM_1 / TRIGGER_VISUAL / EXHAUSTED / ELITE 的分支组中。

### Card.cs — LOCATION_ACTION_COOLDOWN + EXHAUSTED 联动（行：3201-3216）

```csharp
if (tag != GAME_TAG.LOCATION_ACTION_COOLDOWN)
{
    if (tag - GAME_TAG.BACON_OVERRIDE_BG_COST > 1)
    {
        goto IL_A24;
    }
    goto IL_4F7;
}
else
{
    if (this.m_entity != null && change.oldValue != 0 && change.newValue == 0 && this.m_entity.GetTag(GAME_TAG.EXHAUSTED) == 1)
    {
        this.ShowExhaustedChange(2);
        goto IL_A24;
    }
    goto IL_A24;
}
```

地标的 LOCATION_ACTION_COOLDOWN 变化时，如果冷却刚结束（oldValue != 0, newValue == 0）且 EXHAUSTED 仍为 1，则调用 `ShowExhaustedChange(2)` 触发地标关闭动画。值 2 在 Card 中代表"关闭地标"的动画状态。

### Card.cs — 地标动画逻辑（行：3984-3999）

```csharp
if (!this.m_entity.IsLocation())
{
    bool exhausted = val == 1;
    this.ShowExhaustedChange(exhausted);
    return;
}
if (this.m_entity.GetCurrentHealth() <= 0)
{
    return;
}
if (this.m_entity.GetTag(GAME_TAG.EXHAUSTED) == 1 && this.m_entity.GetTag(GAME_TAG.LOCATION_ACTION_COOLDOWN) == 0)
{
    val = 2;
}
base.StartCoroutine(this.PlayLocationAnimation(val));
```

对于非地标实体，EXHAUSTED 变化直接触发 `ShowExhaustedChange()`。对于地标实体，检查 EXHAUSTED + LOCATION_ACTION_COOLDOWN 的组合状态来决定播放哪种动画：EXHAUSTED=1 且 COOLDOWN=0 时播放值 2（关闭动画），否则播放原始值。

### EntityBase.cs — `IsExhausted()` / `GetLocationCooldown()`（行：574-577 / 482-485）

```csharp
public bool IsExhausted()
{
    return this.HasTag(GAME_TAG.EXHAUSTED);
}

public int GetLocationCooldown()
{
    return this.GetTag(GAME_TAG.EXHAUSTED) + this.GetTag(GAME_TAG.LOCATION_ACTION_COOLDOWN);
}
```

`IsExhausted()` 提供简洁的布尔检查。`GetLocationCooldown()` 将 EXHAUSTED 和 LOCATION_ACTION_COOLDOWN 相加作为地标的"总冷却"——两者都是 1 表示可以第二次点击（关闭），都是 0 表示可以第一次点击（开启）。

### InputManager.cs — 点击英雄技能（行：3421-3436）

```csharp
if (clickedEntity.IsCardButton())
{
    if (!clickedEntity.HasSubCards())
    {
        this.ActivatePlaySpell(card);
    }
    if (clickedEntity.IsHeroPower() || clickedEntity.IsGameModeButton() || (clickedEntity.IsCoinBasedHeroBuddy() && clickedEntity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_2) == 0))
    {
        if (!clickedEntity.HasTag(GAME_TAG.HEROPOWER_UNLIMITED_USES))
        {
            clickedEntity.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 1);
        }
        this.PredictSpentMana(clickedEntity);
    }
    return;
}
```

点击英雄技能或游戏模式按钮后，除非该实体有 HEROPOWER_UNLIMITED_USES tag（无限使用），否则立即设置 EXHAUSTED = 1。同时预扣除法力。

### InputManager.cs — 选项被拒绝（行：3840-3862）

```csharp
entity.GetCard().NotifyTargetingCanceled();
if (entity.IsHeroPower() || entity.IsGameModeButton())
{
    entity.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 0);
}
this.RollbackSpentMana(entity);
```

当选择目标过程中按下取消或服务端拒绝选项时，将 EXHAUSTED 重置为 0（恢复为未使用状态），同时回滚预扣的法力。

### InputManager.cs — 目标选择完成（行：4070-4087）

```csharp
this.ClearBattlecrySourceCard();
this.FinishSubOptions();
if (entity2.IsHeroPower() || entity2.IsGameModeButton())
{
    if (!entity2.HasTag(GAME_TAG.HEROPOWER_UNLIMITED_USES))
    {
        entity2.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 1);
    }
    this.PredictSpentMana(entity2);
}
```

完成目标选择后，再次检查并设置 EXHAUSTED = 1（防止中间取消后又恢复的场景）。与点击时的检查逻辑一致——HEROPOWER_UNLIMITED_USES 豁免。

### ChoiceCardMgr.cs — 取消子选项（行：425-431）

```csharp
card.ActivateHandStateSpells(false);
if (entity.IsHeroPower() || entity.IsGameModeButton())
{
    entity.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 0);
}
this.HideSubOptions(null);
```

取消 Discover/Choose One 等子选项时，将 EXHAUSTED 重置为 0。

### Entity.cs — 酒馆战棋伙伴重置（行：983-994）

```csharp
if (!(component != null))
{
    return;
}
component.EnterStage2();
global::Entity entity5 = heroBuddyCard.GetEntity();
if (entity5 == null)
{
    return;
}
entity5.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 0);
```

酒馆战棋英雄伙伴进入 Stage 2（升级）时，将 EXHAUSTED 重置为 0。

### GameUtils.cs — PowerTask 跳过逻辑（行：1677-1686）

```csharp
if (power.Type == Network.PowerType.TAG_CHANGE)
{
    Network.HistTagChange histTagChange = (Network.HistTagChange)power;
    if (histTagChange.Entity == entityId || histTagChange.Entity == entityId2)
    {
        GAME_TAG tag = (GAME_TAG)histTagChange.Tag;
        if (tag == GAME_TAG.DAMAGE || tag == GAME_TAG.EXHAUSTED)
        {
            powerTask.DoTask();
        }
    }
}
```

在 power history 处理中，EXHAUSTED 与 DAMAGE 一样被标记为需要立即执行的 tag change——它们不会因为其他 tag 相同而被跳过。

### TeammateHeroViewer.cs — 队友英雄技能强制耗尽（行：213-218）

```csharp
protected override void SetViewerSpecificData(Actor actor)
{
    if (actor.GetEntity().IsHeroPower() && this.m_teammateHeroPowerDisabled)
    {
        actor.GetEntity().SetTag<bool>(GAME_TAG.EXHAUSTED, true);
    }
```

双打模式中，如果队友英雄技能被禁用（`m_teammateHeroPowerDisabled`），强制设置 EXHAUSTED = true。

### TeammateViewer.cs — 队友实体视觉判断（行：231-233 / 260）

```csharp
if (entityActor.UseCoinManaGem() && !entityActor.GetEntity().HasTag(GAME_TAG.EXHAUSTED) && entityActor.GetCard().CanShowCoinManaGem())
{
    entityActor.ActivateSpellBirthState(SpellType.COIN_MANA_GEM);
}
```

在设置队友视图数据和更新队友场上 Actor 时，都检查 EXHAUSTED 来决定是否显示硬币法力宝石动画——已耗尽的实体不显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HEROPOWER_UNLIMITED_USES | 4088 | 若存在此 tag，英雄技能使用后不设 EXHAUSTED = 1（无限使用） |
| LOCATION_ACTION_COOLDOWN | 2353 | 地标冷却计数器；与 EXHAUSTED 组合决定地标的开/关两段动画状态 |
| HERO_POWER_DISABLED | 777 | 英雄技能禁用时，EXHAUSTED 影响禁用的视觉表现 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 未耗尽——英雄技能/地标可以点击使用 |
| 1 | 已耗尽——本回合已使用过，不可再次点击（除非有 HEROPOWER_UNLIMITED_USES） |
| 2 | 内部使用——Card 中用于触发地标关闭动画（不被持久化，仅传递给 `ShowExhaustedChange()` / `PlayLocationAnimation()`） |
