# MULLIGAN_STATE (305)

> **Tier 1** 🔵 (客户端可验证) | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag], 4 files, 7 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

MULLIGAN_STATE 追踪玩家在起手调度（Mulligan）阶段的进度状态。值为 TAG_MULLIGAN 枚举类型，DONE 表示该玩家已完成调度。

客户端在三个层面消费此 tag：

1. **调度流程控制**：`MulliganManager` 在恢复调度和判断调度是否结束时检查该 tag 是否为 DONE
2. **UI 响应**：`PlayerLeaderboardMainCardActor` 在调度完成后禁用重抽按钮
3. **服务端事件响应**：`Player.OnTagChanged` 监听 tag 值变为 4 时触发 `ServerHasDealtReplacementCards`

这是一个纯运行时 tag——dbf 无记录，推测值完全由服务端在对局调度阶段写入。客户端只读取，不写入。

### 值的来源

值由服务端在调度阶段写入。TAG_MULLIGAN 枚举的值由服务端控制，客户端只读取 `GetTag<TAG_MULLIGAN>(GAME_TAG.MULLIGAN_STATE)`。

### 生命周期

对局开始时服务端初始化该 tag，随着调度进行更新到 DONE。推测一旦设为 DONE，在对局剩余时间内不再变化。客户端在调度 UI 更新和 tag 变更回调中读取。

## 代码引用

### MulliganManager.cs — `ResumeMulligan()`（行：959-974）

```csharp
private IEnumerator ResumeMulligan()
{
    this.m_resuming = true;
    foreach (global::Player player in GameState.Get().GetPlayerMap().Values)
    {
        if (player.GetTag<TAG_MULLIGAN>(GAME_TAG.MULLIGAN_STATE) == TAG_MULLIGAN.DONE)
        {
            if (player.IsFriendlySide())
            {
                this.friendlyPlayerHasReplacementCards = true;
            }
            else
            {
                this.opponentPlayerHasReplacementCards = true;
            }
        }
```

恢复调度时，遍历所有玩家检查 MULLIGAN_STATE 是否为 DONE，确认哪些玩家的替换卡牌已发放。

### MulliganManager.cs — 调度主流程（行：1476-1486）

```csharp
global::Player friendlySidePlayer = GameState.Get().GetFriendlySidePlayer();
this.friendlyPlayerGoesFirst = friendlySidePlayer.HasTag(GAME_TAG.FIRST_PLAYER);
this.GetStartingLists();
bool isMulliganOver = false;
bool shouldSendTelemetry = true;
TAG_MULLIGAN tag = GameState.Get().GetFriendlySidePlayer().GetTag<TAG_MULLIGAN>(GAME_TAG.MULLIGAN_STATE);
if (this.m_startingCards.Count != 0)
{
    if (tag != TAG_MULLIGAN.DONE)
    {
        goto IL_31F;
    }
}
```

调度主流程读取当前玩家的 MULLIGAN_STATE，如果未完成且起始手牌已发出，进入等待完成的分支。

### Player.cs — `OnTagChanged()` 调度完成回调（行：1137-1150）

```csharp
else if (tag <= GAME_TAG.MULLIGAN_STATE)
{
    if (tag != GAME_TAG.TEMP_RESOURCES)
    {
        if (tag != GAME_TAG.MULLIGAN_STATE)
        {
            return;
        }
        if (change.newValue == 4 && MulliganManager.Get() != null)
        {
            MulliganManager.Get().ServerHasDealtReplacementCards(this.IsFriendlySide());
            return;
        }
        return;
    }
}
```

当 MULLIGAN_STATE 变化且 `newValue == 4`（推测对应 TAG_MULLIGAN.DONE 或其他完成状态），通知 MulliganManager 服务端已发放替换卡牌。

### Player.cs — `OnTagChanged()` tag 范围分界点（行：1598-1601）

```csharp
else if (tag <= GAME_TAG.HERO_POWER_DOUBLE)
{
    if (tag != GAME_TAG.MULLIGAN_STATE)
    {
        if (tag - GAME_TAG.SPELLPOWER_DOUBLE > 1)
```

此处 MULLIGAN_STATE 作为 OnTagChanged 大型 switch 中的数值范围分界点出现，用于跳转到正确分支，非功能性消费。

### PlayerLeaderboardMainCardActor.cs — `UpdateMulliganRerollButton()`（行：151-156）

```csharp
public void UpdateMulliganRerollButton(bool? overrideEnabled = null, bool clearForceDisabledState = false)
{
    if (GameState.Get().GetFriendlySidePlayer().GetTag<TAG_MULLIGAN>(GAME_TAG.MULLIGAN_STATE) == TAG_MULLIGAN.DONE)
    {
        return;
    }
```

当 MULLIGAN_STATE 为 DONE 时，跳过重抽按钮的更新（调度已完成，不需要再更新重抽 UI）。

### Tags.cs — `DebugTag()`（行：7, 74-76）

```csharp
public static string DebugTag(int tag, int val)
{
    // ...
    if (game_TAG == GAME_TAG.MULLIGAN_STATE)
    {
        goto IL_133;
    }
```

调试工具中将 MULLIGAN_STATE 作为特殊 tag 处理，单独转换为可读字符串。

### TAG_MULLIGAN.cs — 枚举定义（行：4-20）

```csharp
public enum TAG_MULLIGAN
{
    INVALID,
    INPUT,
    DEALING,
    WAITING,
    DONE,
    REFRESHING,
    PREREFRESHING
}
```

### GAME_TAG.cs — 枚举定义（行：253）

```csharp
MULLIGAN_STATE = 305,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FIRST_PLAYER | 168 | 调度流程中同时检查——用于确定先后手 |
| STEADY_SHOT_CAN_TARGET | 383 | 同一 OnTagChanged 方法中相邻处理，功能无直接关联 |

## 值语义

**类型**：枚举（TAG_MULLIGAN）

| 值 | 含义 |
|----|------|
| INVALID | 初始/无效状态 |
| INPUT | 等待玩家选择调度的卡牌 |
| DEALING | 正在发放替换卡牌 |
| WAITING | 等待服务端响应 |
| DONE | 调度完成（客户端多处检查此值） |
| REFRESHING | 正在刷新/重抽 |
| PREREFRESHING | 刷新前的预处理 |

TAG_MULLIGAN 枚举定义（TAG_MULLIGAN.cs）含 7 个值，DONE 对应数值 4（与 Player.cs:1145 的 `newValue == 4` 一致）。
