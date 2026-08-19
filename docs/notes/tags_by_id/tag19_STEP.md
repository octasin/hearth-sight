# STEP (19)

> **Tier 1** | 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 7 files, 15 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> depth: deep

## 机制

STEP 是 GameEntity 上的一个运行时 tag，记录游戏当前所处的阶段/步骤编号。它是游戏状态机的核心标识——整个游戏流程（开局洗牌、抽牌、换牌、主回合各个子阶段、终局结算）都由 STEP 的数值推进来驱动。

STEP 按游戏进程分为三大区间：

- **Begin 阶段（1-4）**：对局开始前的准备阶段，包括 `BEGIN_FIRST` → `BEGIN_SHUFFLE`（洗牌）→ `BEGIN_DRAW`（开局抽牌）→ `BEGIN_MULLIGAN`（换牌）。`GameUtils.IsBeginPhase()` 判断 `step <= BEGIN_MULLIGAN`。
- **Main 阶段（5-20）**：每个回合的实际流程，从 `MAIN_BEGIN` 到 `MAIN_POST_ACTION`。`GameUtils.IsMainPhase()` 判断 `step - MAIN_BEGIN <= 8 || step - MAIN_CLEANUP <= 4`。
- **Final 阶段（14-15）**：对局收尾，`FINAL_WRAPUP`（终局结算、清场）→ `FINAL_GAMEOVER`（游戏结束、胜负判定）。

客户端大量读取 STEP 来判断当前是否可以执行特定操作（如出牌、攻击、结束回合），以及控制 UI 显示（换牌界面、胜利/失败画面）。STEP 与 NEXT_STEP(198) 紧密配合：STEP 是当前阶段，NEXT_STEP 是即将进入的阶段，常用于预测和预处理。

### 值的来源

纯运行时数据，由服务端通过 power 脚本驱动——服务端在每个阶段切换时更新 GameEntity 的 STEP tag，通过 `Network.HistTagChange` 协议消息推送给客户端。不在 dbf 中静态设置。

### 生命周期

- **写入**：仅服务端。在回合各阶段切换时服务端更新 GameEntity 的 STEP tag，并通过网络发送给客户端。
- **读取**：客户端在多处读取。GameEntity 在实时 tag 初始化（`InitRealTimeValues`）和实时 tag 变更（`OnRealTimeTagChanged`）时缓存 STEP 值到 `m_realTimeStep`；GameState 提供一系列 `Is*` 方法供各系统查询当前阶段。
- **变化频率**：每个回合内多次变化（从 `MAIN_BEGIN` 到 `MAIN_POST_ACTION` 共 16 个步骤，部分步骤如 `MAIN_ACTION` 可能循环）。不跨对局保留。

## 代码引用

### GAME_TAG.cs — enum 定义（行：31-35）

```csharp
// Token: 0x04010984 RID: 67972
TURN = 20,
// Token: 0x04010985 RID: 67973
STEP = 19,
// Token: 0x04010986 RID: 67974
NEXT_STEP = 198,
// Token: 0x04010987 RID: 67975
ACTION_STEP_TYPE = 1700,
```

STEP 在 GAME_TAG 枚举中定义为 19，与 TURN(20)、NEXT_STEP(198)、ACTION_STEP_TYPE(1700) 相邻，四者共同构成游戏阶段/时序体系。

### TAG_STEP.cs — 值枚举定义（行：4-48）

```csharp
public enum TAG_STEP
{
    INVALID,                  // 0
    BEGIN_FIRST,              // 1
    BEGIN_SHUFFLE,            // 2
    BEGIN_DRAW,               // 3
    BEGIN_MULLIGAN,           // 4
    MAIN_BEGIN,               // 5
    MAIN_READY,               // 6
    MAIN_RESOURCE,            // 7
    MAIN_DRAW,                // 8
    MAIN_START,               // 9
    MAIN_ACTION,              // 10
    MAIN_COMBAT,              // 11
    MAIN_END,                 // 12
    MAIN_NEXT,                // 13
    FINAL_WRAPUP,             // 14
    FINAL_GAMEOVER,           // 15
    MAIN_CLEANUP,             // 16
    MAIN_START_TRIGGERS,      // 17
    MAIN_SET_ACTION_STEP_TYPE, // 18
    MAIN_PRE_ACTION,          // 19
    MAIN_POST_ACTION          // 20
}
```

STEP tag 的值直接对应 `TAG_STEP` 枚举的 int 值，共 21 个状态。

### GameEntity.cs — `InitRealTimeValues()`（行：594-638）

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
        else if (name != GAME_TAG.COIN_MANA_GEM) ...
    }
}
```

对局初始化时，从服务端下发的实时 tag 列表中提取 STEP 值，调用 `SetRealTimeStep(tag.Value)` 缓存到 `m_realTimeStep` 字段，作为客户端侧的步数镜像。

### GameEntity.cs — `OnRealTimeTagChanged()`（行：642-658）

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
    else
    {
        if (tag == GAME_TAG.TURN) ...
    }
}
```

对局进行中通过实时通道收到 tag 变更通知时，STEP 变更调用 `SetRealTimeStep` 更新客户端侧镜像。

### GameEntity.cs — `SetRealTimeStep()`（行：771-774）

```csharp
private void SetRealTimeStep(int step)
{
    this.m_realTimeStep = step;
}
```

`m_realTimeStep` 是客户端侧的 STEP 镜像值，仅用于本地的实时性判断（如 `IsMulliganActiveRealTime`），不影响服务端状态。

### GameState.cs — 阶段判断方法（行：960-999）

```csharp
// 行 960-962
public bool IsActionStep()
{
    return this.m_gameEntity != null
        && this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.STEP) == TAG_STEP.MAIN_ACTION;
}

// 行 972-974
public bool IsFinalWrapupStep()
{
    return this.m_gameEntity != null
        && this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.STEP) == TAG_STEP.FINAL_WRAPUP;
}

// 行 978-980
public bool IsBeginPhase()
{
    return this.m_gameEntity != null
        && GameUtils.IsBeginPhase(this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.STEP));
}

// 行 984-986
public bool IsPastBeginPhase()
{
    return this.m_gameEntity != null
        && GameUtils.IsPastBeginPhase(this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.STEP));
}

// 行 990-992
public bool IsMainPhase()
{
    return this.m_gameEntity != null
        && GameUtils.IsMainPhase((TAG_STEP)this.m_gameEntity.GetTag(GAME_TAG.STEP));
}

// 行 996-998
public bool IsMulliganPhase()
{
    return this.m_gameEntity != null
        && this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.STEP) == TAG_STEP.BEGIN_MULLIGAN;
}
```

GameState 提供一组便捷查询方法，从 GameEntity 读取当前 STEP 值判断所处阶段，供 UI 和逻辑层各处使用。

### GameState.cs — `IsMulliganPhasePending()`（行：1002-1032）

```csharp
public bool IsMulliganPhasePending()
{
    if (this.m_gameEntity == null) return false;
    if (this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.NEXT_STEP) == TAG_STEP.BEGIN_MULLIGAN)
        return true;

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

判断换牌阶段是否即将到来：先检查 NEXT_STEP 是否已是 `BEGIN_MULLIGAN`(4)，若不是则遍历待处理的 power 任务队列，查找是否有任务将 STEP 或 NEXT_STEP 设为 4。

### StandardGameEntity.cs — `OnTagChanged()`（行：7-36）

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
                    GameState.Get().SetMulliganBusy(true);
            }
            else if (change.newValue == 10
                     && (change.oldValue == 9 || change.oldValue == 19))
            {
                GameState.Get().GetTimeTracker().ResetAccruedLostTime();
                if (GameState.Get().IsLocalSidePlayerTurn())
                    TurnStartManager.Get().BeginPlayingTurnEvents();
            }
        }
    }
    else if (change.newValue == 4)
    {
        MulliganManager.Get().BeginMulligan();
    }
    base.OnTagChanged(change);
}
```

标准对局实体对 STEP 变化的响应：
- STEP 变为 4（`BEGIN_MULLIGAN`）：启动换牌界面
- 忽略 STEP 的其他变化（由 MissionEntity 层进一步处理）
- 监听 NEXT_STEP 变化：NEXT_STEP=6（`MAIN_READY`）时标记换牌忙状态；NEXT_STEP=10（`MAIN_ACTION`，从 `MAIN_START`=9 或 `MAIN_PRE_ACTION`=19 转入）时重置计时器并触发回合事件

### MissionEntity.cs — `OnTagChanged()`（行：52-84）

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
                    this.HandleMainReadyStep();
                else if (change.newValue == 10
                         && (change.oldValue == 9 || change.oldValue == 19)
                         && GameState.Get().IsLocalSidePlayerTurn())
                    TurnStartManager.Get().BeginPlayingTurnEvents();
            }
        }
        else if (change.newValue == 4)
        {
            this.HandleMulliganTagChange();
        }
        else if (change.newValue == 10
                 && (change.oldValue == 9 || change.oldValue == 19)
                 && !GameState.Get().IsFriendlySidePlayerTurn())
        {
            this.HandleStartOfTurn(base.GetTag(GAME_TAG.TURN));
        }
    }
    else
    {
        this.HandleMissionEvent(change.newValue);
    }
    base.OnTagChanged(change);
}
```

MissionEntity（冒险模式基类）对 STEP 变化的处理：
- STEP=4（`BEGIN_MULLIGAN`）：调用 `HandleMulliganTagChange()` 处理换牌
- STEP=10（`MAIN_ACTION`，从 `MAIN_START`=9 或 `MAIN_PRE_ACTION`=19 转入）且在对手回合：调用 `HandleStartOfTurn()` 处理对手回合开始
- NEXT_STEP=6：调用 `HandleMainReadyStep()` 处理回合就绪
- NEXT_STEP=10 且己方回合：触发回合事件播放

### GameUtils.cs — 阶段判断辅助方法（行：1438-1452）

```csharp
public static bool IsBeginPhase(TAG_STEP step)
{
    return step <= TAG_STEP.BEGIN_MULLIGAN;
}

public static bool IsPastBeginPhase(TAG_STEP step)
{
    return !GameUtils.IsBeginPhase(step);
}

public static bool IsMainPhase(TAG_STEP step)
{
    return step - TAG_STEP.MAIN_BEGIN <= 8 || step - TAG_STEP.MAIN_CLEANUP <= 4;
}
```

静态工具方法，供各系统在不持有 GameEntity 引用时判断 STEP 值的阶段归属。`IsMainPhase` 覆盖 MAIN_BEGIN(5) 至 MAIN_NEXT(13) 以及 MAIN_CLEANUP(16) 至 MAIN_POST_ACTION(20) 两个区间。

### MulliganManager.cs — 换牌结束检测（行：1173-1182）

```csharp
Network.PowerHistory power = powerTask.GetPower();
if (power.Type == Network.PowerType.TAG_CHANGE)
{
    Network.HistTagChange histTagChange = power as Network.HistTagChange;
    if (histTagChange.Tag == 198 && GameUtils.IsPastBeginPhase((TAG_STEP)histTagChange.Value))
    {
        return true;
    }
}
```

MulliganManager 通过检查 NEXT_STEP（tag 198）的新值是否已超出 Begin 阶段来判断换牌是否结束。

### ICC_03_SECRETS.cs — `CustomChoiceBannerText()`（行：85-97）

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
            // ...
            }
        }
    }
    return text;
}
```

冰封王座冒险中，在 `MAIN_START` 阶段（STEP=9）根据当前 mission event 显示自定义选择横幅文本。

### LOE03_AncientTemple.cs — `CustomChoiceBannerText()`（行：85-97）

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
            // ...
            }
        }
    }
    return text;
}
```

探险者协会冒险中，同样在 `MAIN_START` 阶段读取 STEP 以决定显示的自定义横幅文本。

### Tags.cs — `DebugTag()`（行：7-104）

```csharp
public static string DebugTag(int tag, int val)
{
    string arg = tag.ToString();
    // (try to cast to GAME_TAG enum name)
    // ...
    if (game_TAG == GAME_TAG.STEP)
        goto IL_DC;
    // ...
    IL_DC:
    try
    {
        TAG_STEP tag_STEP = (TAG_STEP)val;
        arg2 = tag_STEP.ToString();
        goto IL_1DA;
    }
    catch (Exception) { goto IL_1DA; }
    // ...
    return arg + ": " + arg2;
}
```

调试输出时，将 STEP 的数值（如 10）转换为 `TAG_STEP` 枚举名（如 "MAIN_ACTION"），NEXT_STEP 也使用相同的 IL_DC 分支。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NEXT_STEP | 198 | STEP 是当前阶段，NEXT_STEP 是即将进入的阶段。值域同为 TAG_STEP 枚举。`IsMulliganPhasePending` 同时检查两者；StandardGameEntity / MissionEntity 的 `OnTagChanged` 中也并列处理两者的变化。 |
| ACTION_STEP_TYPE | 1700 | `IsMainPhase` 和 `GetActionStepType` 在 GameState 中相邻定义，一起使用来细分 MAIN_ACTION 阶段内的行动类型。 |
| TURN | 20 | STEP 表示回合内阶段，TURN 表示回合数。GameEntity 初始化/变更时两者并列处理。 |
| MISSION_EVENT | 6 | 冒险模式中与 STEP 配合：在特定 STEP（如 MAIN_START=9）下根据 MISSION_EVENT 值显示定制内容（ICC_03_SECRETS、LOE03_AncientTemple）。 |

## 值语义

**类型**：枚举（`TAG_STEP`）

| 值 | 枚举名 | 含义 |
|----|--------|------|
| 0 | INVALID | 无效/未初始化 |
| 1 | BEGIN_FIRST | 对局开始第一步 |
| 2 | BEGIN_SHUFFLE | 洗牌阶段 |
| 3 | BEGIN_DRAW | 初始抽牌 |
| 4 | BEGIN_MULLIGAN | 换牌阶段 |
| 5 | MAIN_BEGIN | 回合开始 |
| 6 | MAIN_READY | 回合就绪 |
| 7 | MAIN_RESOURCE | 法力水晶增长 |
| 8 | MAIN_DRAW | 回合抽牌 |
| 9 | MAIN_START | 回合开始触发（随从异能、奥秘等） |
| 10 | MAIN_ACTION | 主行动阶段（玩家可出牌/攻击/使用技能） |
| 11 | MAIN_COMBAT | 战斗结算 |
| 12 | MAIN_END | 回合结束触发 |
| 13 | MAIN_NEXT | 切换到下一回合 |
| 14 | FINAL_WRAPUP | 终局结算（胜负判定、清场） |
| 15 | FINAL_GAMEOVER | 游戏结束 |
| 16 | MAIN_CLEANUP | 回合清理（移除临时效果等） |
| 17 | MAIN_START_TRIGGERS | 回合开始触发处理 |
| 18 | MAIN_SET_ACTION_STEP_TYPE | 设置行动步骤子类型 |
| 19 | MAIN_PRE_ACTION | 行动前处理 |
| 20 | MAIN_POST_ACTION | 行动后处理 |