# STEP (19)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 7 files, 15 call sites, depth: deep
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

STEP 是 GameEntity 上的运行时 tag，表示当前回合所处的阶段（phase）。值类型是 `TAG_STEP` 枚举，由服务端在回合推进时写入。一个回合会按顺序经过多个 STEP：从 `BEGIN_MULLIGAN` 开始，经 `MAIN_START`、`MAIN_ACTION` 等，到 `FINAL_WRAPUP` 结束。

客户端广泛读取 STEP 来驱动 UI 行为：判断当前是否为行动阶段、是否处于 Mulligan 阶段、是否已过 Begin 阶段等。写入方未在客户端代码中出现，值完全由服务端控制。

### 值的来源

服务端实时推送：`InitRealTimeValues()` 在连接初始化时设置、`OnRealTimeTagChanged()` 在回合推进时更新。客户端内部有 `SetRealTimeStep()` 做本地缓存，但原始数据源是服务端。

### 生命周期

- **写入**：服务端在回合阶段切换时通过 tag change 推送新值
- **读取**：GameState、GameEntity 和 MissionEntity 子类广泛读取
- **变化**：每个回合会经历多个 STEP 值，按服务端时序线性推进
- **持久性**：对局内保持，直到下一个 STEP 推送覆盖

## 代码引用

### GameEntity.cs — `InitRealTimeValues()`（行：594-639）

```csharp
public override void InitRealTimeValues(List<Network.Entity.Tag> tags)
{
    base.InitRealTimeValues(tags);
    foreach (Network.Entity.Tag tag in tags)
    {
        GAME_TAG name = (GAME_TAG)tag.Name;
        if (name <= GAME_TAG.TURN)
        {
            if (name != GAME_TAG.STEP)
            {
                if (name == GAME_TAG.TURN)
                {
                    this.SetRealTimeTurn(tag.Value);
                    GameState.Get().TriggerTurnTimerUpdateForTurn(tag.Value);
                }
            }
            else
            {
                this.SetRealTimeStep(tag.Value);
            }
        }
        // ... COIN_MANA_GEM, BOARD_VISUAL_STATE, BACON_ALT_TAVERN_IN_PROGRESS
    }
}
```

连接初始化时，服务端下发的 STEP 值通过 `SetRealTimeStep()` 缓存到 GameEntity 本地。

### GameEntity.cs — `OnRealTimeTagChanged()`（行：642-657）

```csharp
public override void OnRealTimeTagChanged(Network.HistTagChange change)
{
    GAME_TAG tag = (GAME_TAG)change.Tag;
    if (tag <= GAME_TAG.STEP)
    {
        if (tag == GAME_TAG.MISSION_EVENT)
        {
            this.HandleRealTimeMissionEvent(change.Value);
            return;
        }
        if (tag != GAME_TAG.STEP)
        {
            return;
        }
        this.SetRealTimeStep(change.Value);
        return;
    }
    // ... TURN handling
}
```

服务端推送实时 tag 变化时，STEP 更新通过 `SetRealTimeStep()` 实时应用。与 MISSION_EVENT 在同一个条件分支中处理。

### GameState.cs — `IsActionStep()` / `IsFinalWrapupStep()` / `IsBeginPhase()` 等（行：960-998）

```csharp
public bool IsActionStep()
{
    return this.m_gameEntity != null && this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.STEP) == TAG_STEP.MAIN_ACTION;
}

public bool IsFinalWrapupStep()
{
    return this.m_gameEntity != null && this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.STEP) == TAG_STEP.FINAL_WRAPUP;
}

public bool IsBeginPhase()
{
    return this.m_gameEntity != null && GameUtils.IsBeginPhase(this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.STEP));
}

public bool IsPastBeginPhase()
{
    return this.m_gameEntity != null && GameUtils.IsPastBeginPhase(this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.STEP));
}

public bool IsMainPhase()
{
    return this.m_gameEntity != null && GameUtils.IsMainPhase((TAG_STEP)this.m_gameEntity.GetTag(GAME_TAG.STEP));
}

public bool IsMulliganPhase()
{
    return this.m_gameEntity != null && this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.STEP) == TAG_STEP.BEGIN_MULLIGAN;
}
```

GameState 提供了多个封装方法，将 STEP 值与具体 `TAG_STEP` 枚举值比较。这些方法被各处 UI/逻辑代码调用，而非直接读 STEP tag。

### GameState.cs — `IsMulliganPhasePending()`（行：1002-1031）

```csharp
public bool IsMulliganPhasePending()
{
    if (this.m_gameEntity == null)
    {
        return false;
    }
    if (this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.NEXT_STEP) == TAG_STEP.BEGIN_MULLIGAN)
    {
        return true;
    }
    bool foundMulliganStep = false;
    int gameEntityId = this.m_gameEntity.GetEntityId();
    this.m_powerProcessor.ForEachTaskList(delegate(int queueIndex, PowerTaskList taskList)
    {
        List<PowerTask> taskList2 = taskList.GetTaskList();
        for (int i = 0; i < taskList2.Count; i++)
        {
            Network.HistTagChange histTagChange = taskList2[i].GetPower() as Network.HistTagChange;
            if (histTagChange != null && histTagChange.Entity == gameEntityId)
            {
                GAME_TAG tag = (GAME_TAG)histTagChange.Tag;
                if ((tag == GAME_TAG.STEP || tag == GAME_TAG.NEXT_STEP) && histTagChange.Value == 4)
                {
                    foundMulliganStep = true;
                    return;
                }
            }
        }
    });
    return foundMulliganStep;
}
```

预测 Mulligan 是否即将到来：检查 NEXT_STEP 的当前值，同时扫描待处理的 PowerTask 队列中是否有即将推送的 STEP/NEXT_STEP tag change。

### MissionEntity.cs — `OnTagChanged()`（行：52-69）

```csharp
public override void OnTagChanged(TagDelta change)
{
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag != GAME_TAG.MISSION_EVENT)
    {
        if (tag != GAME_TAG.STEP)
        {
            if (tag == GAME_TAG.NEXT_STEP)
            {
                if (change.newValue == 6)
                {
                    this.HandleMainReadyStep();
                }
                else if (change.newValue == 10 && (change.oldValue == 9 || change.oldValue == 19) && ...)
                {
                    TurnStartManager.Get().BeginPlayingTurnEvents();
                }
            }
```

MissionEntity 监视 NEXT_STEP 的变化来触发特定阶段的逻辑：值为 6 时调用 `HandleMainReadyStep()`，值为 10 时开始播放回合事件。STEP 本身在 MissionEntity 中的分支是空操作（不做额外处理），实际业务逻辑走 NEXT_STEP。

### StandardGameEntity.cs — `OnTagChanged()`（行：7-30）

```csharp
public override void OnTagChanged(TagDelta change)
{
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag != GAME_TAG.STEP)
    {
        if (tag == GAME_TAG.NEXT_STEP)
        {
            if (change.newValue == 6)
            {
                if (GameState.Get().IsMulliganManagerActive())
                {
                    GameState.Get().SetMulliganBusy(true);
                }
            }
            else if (change.newValue == 10 && (change.oldValue == 9 || change.oldValue == 19))
            {
                GameState.Get().GetTimeTracker().ResetAccruedLostTime();
                if (GameState.Get().IsLocalSidePlayerTurn())
                {
                    TurnStartManager.Get().BeginPlayingTurnEvents();
                }
            }
        }
```

StandardGameEntity（标准模式）同样在 NEXT_STEP 变化时触发行为——值 6 时设置 Mulligan 忙碌状态，值 10 时重置计时器并开始回合事件。STEP 自身的 tag change 在此分支中不触发额外行为。

### ICC_03_SECRETS.cs — `CustomChoiceBannerText()`（行：85-101）

```csharp
public override string CustomChoiceBannerText()
{
    if (base.GetTag<TAG_STEP>(GAME_TAG.STEP) == TAG_STEP.MAIN_START)
    {
        string text = null;
        int mostRecentMissionEvent = this.m_mostRecentMissionEvent;
        if (mostRecentMissionEvent != 4)
        {
            switch (mostRecentMissionEvent)
            {
            case 10:
                text = "MISSION_GLOWING_POOL";
                break;
            case 11:
                text = "MISSION_PIT_OF_SPIKES";
                break;
            case 12:
                // ...
```

冒险模式关卡（ICC 冰封王座）在 `MAIN_START` 阶段根据最近的 MISSION_EVENT 值返回自定义选择横幅文本。STEP 用于确定时机，MISSION_EVENT 用于确定内容。

### LOE03_AncientTemple.cs — `CustomChoiceBannerText()`（行：85-101）

同样的模式：探险者协会关卡在 `MAIN_START` 阶段根据 MISSION_EVENT 返回自定义横幅文本。与 ICC_03_SECRETS.cs 代码结构完全一致。

### Tags.cs — `DebugTagValue()`（行：17-34）

```csharp
game_TAG = (GAME_TAG)tag;
if (game_TAG <= GAME_TAG.ZONE)
{
    if (game_TAG == GAME_TAG.PLAYSTATE)
    {
        goto IL_F9;
    }
    if (game_TAG == GAME_TAG.STEP)
    {
        goto IL_DC;
    }
    if (game_TAG != GAME_TAG.ZONE)
    {
        goto IL_1DA;
    }
}
```

调试/日志工具 Tags.cs 中，STEP 是一个特殊处理的 tag——用了专门的格式化分支 (`IL_DC`) 来显示其 `TAG_STEP` 枚举值而非原始数字。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NEXT_STEP | 198 | 预通知下一个 STEP；MissionEntity/StandardGameEntity 监听 NEXT_STEP 而非 STEP 来提前布局 |
| TURN | 20 | 回合编号；与 STEP 在同一个 `InitRealTimeValues` / `OnRealTimeTagChanged` 分支中联合处理 |
| MISSION_EVENT | 6 | 冒险模式中 STEP + MISSION_EVENT 组合驱动自定义 UI 文本；两者在 GameEntity.OnRealTimeTagChanged 中处于相邻分支 |
| ACTION_STEP_TYPE | 1700 | 行动阶段细分类型；GameState.GetActionStepType() 在同一上下文中读取该 tag |

## 值语义

**类型**：枚举（TAG_STEP）

| 值 | 含义 |
|----|------|
| 1 | BEGIN_FIRST |
| 2 | BEGIN_SHUFFLE |
| 3 | BEGIN_DRAW |
| 4 | BEGIN_MULLIGAN |
| 5 | MAIN_BEGIN |
| 6 | MAIN_READY |
| 7 | MAIN_RESOURCE |
| 8 | MAIN_DRAW |
| 9 | MAIN_START |
| 10 | MAIN_ACTION |
| 11 | MAIN_COMBAT |
| 12 | MAIN_END |
| 13 | MAIN_NEXT |
| 14 | FINAL_WRAPUP |
| 15 | FINAL_GAMEOVER |
| 16 | MAIN_CLEANUP |
| 17 | MAIN_START_TRIGGERS |
| 18 | MAIN_SET_ACTION_STEP_TYPE |
| 19 | MAIN_PRE_ACTION |
| 20 | MAIN_POST_ACTION |

具体哪些 STEP 在标准模式/冒险中出现由服务端规则决定，客户端仅响应推送。
