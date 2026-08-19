# WAIT_FOR_PLAYER_RECONNECT_PERIOD (860)

## 机制

控制游戏等待对手重连的时间。当对手断开连接时，服务端将此 tag 设置到 GameEntity 上，客户端读取后显示重连等待弹窗并开始倒计时。

完整工作流程：
1. 服务端检测到玩家断线，将 `WAIT_FOR_PLAYER_RECONNECT_PERIOD` 设置为等待秒数（通过 `HistTagChange` 推送）
2. 客户端 `PreprocessRealTimeTagChange` 捕获此 tag 变更——不走常规实体 tag 更新流程，直接调用 `HandleWaitForOpponentReconnectPeriod`
3. 将 tag 值同步写入 `m_gameEntity`
4. 若 periodInSeconds > 0：弹出等待对手重连的 UI 弹窗，将回合计时器设为正无穷（隐藏 timer），更新玩家在线状态（`GameMgr.Get().UpdatePresence()`）
5. 启动 `IncreaseWaitForOpponentReconnectPeriod` 协程——周期性更新弹窗显示的剩余时间
6. 若 periodInSeconds = 0：停止协程，关闭弹窗，恢复正常游戏 UI
7. 弹窗内显示格式化的等待时间（分:秒），区分旁观者模式（不同文本 key）

游戏创建时也会检查 GameEntity 是否已携带此 tag——如果创建时就有值（如重连进入一场已有等待状态的游戏），立即触发重连等待流程。

CARD_TAG 中 0 条记录 —— 此 tag 不在卡牌数据中定义，完全由服务端在运行时动态设置。

### 值的来源

服务端运行时设置。此 tag 属于 GameEntity 级别（非卡牌实体），由网络层 `HistTagChange` 推送。不在 dbf 中，无静态定义。

### 生命周期

- **写入**：服务端通过 `HistTagChange` 推送，客户端在 `PreprocessRealTimeTagChange` 中接收并写入 `m_gameEntity`；`HandleWaitForOpponentReconnectPeriod` 中的 `SetTag` 调用为本地同步
- **读取**：客户端在游戏创建初始化阶段（`OnRealTimeFullEntity` 之后）检查一次；`GameUtils.IsWaitingForOpponentReconnect()` 在 UI 逻辑中查询
- **变化**：对局期间可由服务端多次更新——从 >0 变为 0 触发弹窗关闭（重连成功或超时）。客户端 `IncreaseWaitForOpponentReconnectPeriod` 协程不修改 tag 值，仅更新 UI 显示

## 代码引用

### GameState.cs — `PreprocessRealTimeTagChange()`（行：1363-1387）

```csharp
private void PreprocessRealTimeTagChange(global::Entity entity, Network.HistTagChange change)
{
    GAME_TAG tag = (GAME_TAG)change.Tag;
    if (tag != GAME_TAG.PLAYSTATE)
    {
        if (tag != GAME_TAG.CANT_PLAY)
        {
            if (tag != GAME_TAG.WAIT_FOR_PLAYER_RECONNECT_PERIOD)
            {
                return;
            }
            this.HandleWaitForOpponentReconnectPeriod(change.Value);
            return;
        }
        else if (change.Value > 0)
        {
            this.OnCantPlay(entity);
        }
    }
    else if (GameUtils.IsGameOverTag(change.Entity, change.Tag, change.Value))
    {
        this.OnRealTimeGameOver(change);
        return;
    }
}
```

实时 tag 变更预处理——`WAIT_FOR_PLAYER_RECONNECT_PERIOD` 是三个被特殊拦截的 tag 之一（另外两个是 PLAYSTATE 和 CANT_PLAY），会绕过常规实体 tag 更新流程，直接交由专门的 handler 处理。

### GameState.cs — `HandleWaitForOpponentReconnectPeriod()`（行：1390-1407）

```csharp
private void HandleWaitForOpponentReconnectPeriod(int periodInSeconds)
{
    this.m_gameEntity.SetTag(GAME_TAG.WAIT_FOR_PLAYER_RECONNECT_PERIOD, periodInSeconds);
    if (periodInSeconds > 0)
    {
        this.ShowWaitForOpponentReconnectPopup(periodInSeconds);
        TurnTimerUpdate turnTimerUpdate = new TurnTimerUpdate();
        turnTimerUpdate.SetSecondsRemaining(float.PositiveInfinity);
        turnTimerUpdate.SetEndTimestamp(float.PositiveInfinity);
        turnTimerUpdate.SetShow(false);
        this.TriggerTurnTimerUpdate(turnTimerUpdate);
    }
    else
    {
        this.HideWaitForOpponentReconnectPopup();
    }
    GameMgr.Get().UpdatePresence();
}
```

核心处理逻辑：将值写入 GameEntity，>0 显示弹窗并暂停回合计时器（设为正无穷以隐藏 timer UI 元素），=0 关闭弹窗。`UpdatePresence()` 更新玩家在线状态（对战平台显示）。

### GameState.cs — 游戏初始化检查（行：4186-4189）

```csharp
if (this.m_gameEntity.HasTag(GAME_TAG.WAIT_FOR_PLAYER_RECONNECT_PERIOD))
{
    this.HandleWaitForOpponentReconnectPeriod(this.m_gameEntity.GetTag(GAME_TAG.WAIT_FOR_PLAYER_RECONNECT_PERIOD));
}
```

游戏创建完成（所有 FullEntity 加载完毕）后，检查 GameEntity 是否已带有此 tag。若已设置（如重连进入一场已开始的游戏），立即触发等待流程。

### GameState.cs — `ShowWaitForOpponentReconnectPopup()`（行：1410-1432）、`HideWaitForOpponentReconnectPopup()`（行：1447-1459）、`UpdateWaitForOpponentReconnectPopup()`（行：1462-1473）

弹窗的显示/隐藏/更新逻辑。弹窗中显示格式化的等待时间（分:秒），文本通过 `GLOBAL_WAIT_FOR_OPPONENT_RECONNECT` 或 `GLOBAL_WAIT_FOR_OPPONENT_RECONNECT_SPECTATOR` 字符串本地化。

`ShowWaitForOpponentReconnectPopup` 中还启动了 `IncreaseWaitForOpponentReconnectPeriod` 协程（传入 `Gameplay.Get().WaitForOpponentToken`），用于周期性更新弹窗上的剩余时间显示。`HideWaitForOpponentReconnectPopup` 通过 `Gameplay.Get().StopIncreaseWaitForOpponentReconnectPeriod()` 停止此协程。

### GameUtils.cs — `IsWaitingForOpponentReconnect()`（行：1323-1326）

```csharp
public static bool IsWaitingForOpponentReconnect()
{
    return GameState.Get() != null 
        && GameState.Get().GetGameEntity().HasTag(GAME_TAG.WAIT_FOR_PLAYER_RECONNECT_PERIOD);
}
```

工具方法，供其他 UI/游戏系统查询是否处于等待对手重连状态。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYSTATE | 204 | 与本 tag 同为 PreprocessRealTimeTagChange 中特殊拦截的 tag |
| CANT_PLAY | 227 | 与本 tag 同为 PreprocessRealTimeTagChange 中特殊拦截的 tag |

## 值语义

**类型**：数值（秒数）

| 值 | 含义 |
|----|------|
| 0 | 无等待或等待结束——不显示弹窗 |
| > 0 | 等待对手重连的秒数，弹窗显示并倒计时 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 具体的超时默认值（如 60 秒）来自哪里 | 服务端逻辑——客户端只接收服务端推送的 periodInSeconds 值，不决定超时长度 | `IncreaseWaitForOpponentReconnectPeriod` 协程仅更新 UI 显示，不计时 |
| 2 | periodInSeconds 从 >0 变为 0 的两种路径（对手重连成功 vs 服务端超时）由谁判定 | 服务端逻辑——客户端被动接收 tag 变更，不主动判定 | 两种路径的弹窗文本相同，客户端无法区分 |
| 3 | 对手等待重连期间，己方的回合时间是否继续消耗 | 客户端代码中仅看到回合计时器 UI 被隐藏（设为正无穷），但 TURN_TIMER 逻辑的核心判定在服务端 | 客户端隐藏 timer 显示不意味时间暂停——服务端可能仍在计时 |
| 4 | 多次重连尝试的超时策略（是否有重试次数上限） | 服务端逻辑 | 客户端仅被动显示弹窗 |
