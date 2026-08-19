# EXHAUSTED (43)

> **Tier 1** | 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag, SetTag], 8 files, 15 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> depth: deep

## 机制

标记一个实体"已使用/已耗尽"——主要是英雄技能（Hero Power）和部分游戏模式按钮的使用状态。值 1 表示已使用（本回合不可再用），0 表示可用。也有特殊值 2 用于地点（Location）的动画状态。

核心语义：
- **英雄技能**：打出英雄技能后设为 1，回合结束时清除（回到 0）。防止同一技能在一回合内使用多次（除非有 `HEROPOWER_UNLIMITED_USES` tag）。
- **GameModeButton**：同英雄技能——使用后设为 1，阻止重复使用。
- **地点（Location）**：EXHAUSTED 与 `LOCATION_ACTION_COOLDOWN` 共同构成地点的冷却计时。`GetLocationCooldown()` = EXHAUSTED + LOCATION_ACTION_COOLDOWN。
- **酒馆伙伴（Hero Buddy）**：有独立的 EXHAUSTED 管理——获得双倍伙伴时设为 0（激活）。

客户端有完整的读写逻辑：InputManager 在使用后设为 1，ChoiceCardMgr 在选择被拒后重置为 0，Card 响应 EXHAUSTED 变化触发视觉反馈（灰显/亮显）。

值的来源：客户端 SetTag 写入（见代码引用），但同时也接受服务端同步（`Network.HistTagChange`）。dbf 无静态记录——纯运行时 tag。

### 生命周期

- **写入**：`InputManager` 在打出英雄技能/按钮后 `SetTagAndHandleChange(EXHAUSTED, 1)`；`ChoiceCardMgr` 在选择被拒后设回 0；服务端回合结束时清除。
- **读取**：`EntityBase.IsExhausted()` 在各地被调用判断状态；UI 层（Card、TeammateViewer）读取决定视觉表现；`GetLocationCooldown()` 组合 EXHAUSTED + LOCATION_ACTION_COOLDOWN 计算冷却。
- **变化**：每回合一次——使用→设为1→回合结束→服务端清除为0。地点有独立冷却机制。

## 代码引用

按子系统分组。

### GAME_TAG.cs — 枚举定义（行：589）
```csharp
EXHAUSTED = 43,
```

### 便捷方法 — EntityBase.cs

**`IsExhausted()`（行：574-577）**
```csharp
public bool IsExhausted()
{
    return this.HasTag(GAME_TAG.EXHAUSTED);
}
```

**`GetLocationCooldown()`（行：482-485）**
```csharp
public int GetLocationCooldown()
{
    return this.GetTag(GAME_TAG.EXHAUSTED) + this.GetTag(GAME_TAG.LOCATION_ACTION_COOLDOWN);
}
```

地点的冷却时间 = EXHAUSTED + LOCATION_ACTION_COOLDOWN 两值之和。

### 写入侧 — InputManager.cs

**打出英雄技能/按钮后设为 EXHAUSTED（行：3427-3434）**
```csharp
if (clickedEntity.IsHeroPower() || clickedEntity.IsGameModeButton()
    || (clickedEntity.IsCoinBasedHeroBuddy()
        && clickedEntity.GetTag(GAME_TAG.TAG_SCRIPT_DATA_ENT_2) == 0))
{
    if (!clickedEntity.HasTag(GAME_TAG.HEROPOWER_UNLIMITED_USES))
    {
        clickedEntity.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 1);
    }
    this.PredictSpentMana(clickedEntity);
}
```

打出英雄技能、游戏模式按钮或特定酒馆伙伴时，设为 1（除非有无限使用 tag）。同时预扣法力。

**Option 被拒后重置（行：3848-3851）**
```csharp
if (entity.IsHeroPower() || entity.IsGameModeButton())
{
    entity.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 0);
}
```

选择目标被取消/被拒时，恢复 EXHAUSTED 为 0。

**选择目标后确认使用（行：4076-4083）**
```csharp
if (entity2.IsHeroPower() || entity2.IsGameModeButton())
{
    if (!entity2.HasTag(GAME_TAG.HEROPOWER_UNLIMITED_USES))
    {
        entity2.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 1);
    }
    this.PredictSpentMana(entity2);
}
```

目标选择完成后再次确认设为 1。

### 读取侧 — ChoiceCardMgr.cs

**选择完成后清除（行：426-429）**
```csharp
if (entity.IsHeroPower() || entity.IsGameModeButton())
{
    entity.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 0);
}
```

选项被选择后，退出子选项模式时清除 EXHAUSTED。

### 视觉响应侧 — Card.cs

**英雄技能禁用变更（行：2966-2985）**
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
    if (GameState.Get().IsTurnStartManagerActive()
        && this.m_entity.IsControlledByFriendlySidePlayer())
    {
        TurnStartManager.Get().NotifyOfExhaustedChange(this, change);
        return;
    }
    this.ShowExhaustedChange(change.newValue);
}
```

英雄技能被禁用时，如果已 EXHAUSTED，保持 disabled=1。由 `TurnStartManager` 或直接 UI 更新处理。

**Tag 变更处理中的 EXHAUSTED 跳过（行：3013）**
```csharp
else if (tag != GAME_TAG.EXHAUSTED)
{
    if (tag != GAME_TAG.ELITE)
    {
        goto IL_A24;
    }
```

EXHAUSTED 的通用 tag 变更被跳过——它的视觉更新走专门的 `ShowExhaustedChange` 路径。

**Frozen 动画分支（行：3213-3218）**
```csharp
if (this.m_entity != null && change.oldValue != 0
    && change.newValue == 0
    && this.m_entity.GetTag(GAME_TAG.EXHAUSTED) == 1)
{
    this.ShowExhaustedChange(2);
    goto IL_A24;
}
```

当 frozen 状态被清除（oldVal != 0, newVal == 0）且实体已 EXHAUSTED 时，显示 EXHAUSTED 变化动画（值 2 = 特殊动画状态）。

**地点动画（行：3994-3998）**
```csharp
if (this.m_entity.GetTag(GAME_TAG.EXHAUSTED) == 1
    && this.m_entity.GetTag(GAME_TAG.LOCATION_ACTION_COOLDOWN) == 0)
{
    val = 2;
}
base.StartCoroutine(this.PlayLocationAnimation(val));
```

当 EXHAUSTED=1 且地点冷却为 0 时，传值 2 给 `PlayLocationAnimation`。

### 酒馆伙伴 — Entity.cs（行：993）
```csharp
entity5.SetTagAndHandleChange<int>(GAME_TAG.EXHAUSTED, 0);
```

双倍酒馆伙伴效果触发时，将伙伴实体设为未消耗状态。

### 模拟/预测 — GameUtils.cs（行：1683）
```csharp
if (tag == GAME_TAG.DAMAGE || tag == GAME_TAG.EXHAUSTED)
{
    powerTask.DoTask();
}
```

在模拟 power 任务时，DAMAGE 和 EXHAUSTED 的变更被立即执行（不延迟），以确保后续计算基于最新状态。

### 队友视角 — TeammateHeroViewer.cs / TeammateViewer.cs

**TeammateHeroViewer.cs（行：217）**
```csharp
if (actor.GetEntity().IsHeroPower() && this.m_teammateHeroPowerDisabled)
{
    actor.GetEntity().SetTag<bool>(GAME_TAG.EXHAUSTED, true);
}
```

队友英雄技能被禁用时，强制设为 EXHAUSTED。

**TeammateViewer.cs（行：231, 260）**
```csharp
if (entityActor.UseCoinManaGem()
    && !entityActor.GetEntity().HasTag(GAME_TAG.EXHAUSTED)
    && entityActor.GetCard().CanShowCoinManaGem())
{
    entityActor.ActivateSpellBirthState(SpellType.COIN_MANA_GEM);
}
```

展示队友实体时，仅当未 EXHAUSTED 时才显示铸币法力宝石法术特效。两处（行 231 和 260）使用相同模式。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LOCATION_ACTION_COOLDOWN | 2353 | 与 EXHAUSTED 组成地点冷却：`GetLocationCooldown()` = EXHAUSTED + LOCATION_ACTION_COOLDOWN |
| HEROPOWER_UNLIMITED_USES | 4088 | InputManager 中：有此 tag 则设 EXHAUSTED 时跳过——无限使用不会被标记为已耗尽 |
| TAG_SCRIPT_DATA_ENT_2 | 5 | InputManager 中：酒馆伙伴使用后设 EXHAUSTED 的条件之一 |

## 值语义

**类型**：数值（int，从 SetTagAndHandleChange<int> 推断）

| 值 | 含义 |
|----|------|
| 0 | 可用——英雄技能/按钮本回合尚未使用 |
| 1 | 已消耗——本回合已使用，不可再用 |
| 2 | 特殊动画状态——用于 Frozen + EXHAUSTED 清除时的过渡动画，或地点的动画状态 |

## dbf 数据

dbf 无记录——纯运行时 tag。
