# BACON_NUMBER_HERO_REFRESH_AVAILABLE (2452)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_NUMBER_HERO_REFRESH_AVAILABLE 存储酒馆战棋中玩家可用的英雄刷新次数。在战棋"选择英雄"阶段（Mulligan），玩家可以使用刷新次数重新随机可选的英雄列表。

客户端在两个位置使用此 tag：
1. **刷新按钮显示**（`MulliganManager.cs`）：读取此 tag 的值来决定是否显示"刷新英雄"按钮——值大于 0 时显示，否则隐藏。
2. **Tag 变更通知**（`Player.cs`）：当此 tag 值变化时，己方玩家通知 `MulliganManager` 更新刷新按钮的显示状态（`OnFriendlyPlayerNumberRefreshAvailableChanged`）。

### 值的来源

dbf 无记录——推测此 tag 的值由服务端根据玩家的战棋特权（如战棋通行证等级）或对局条件设置。客户端只读取和响应变化。

### 生命周期

对局开始时由服务端设置初始刷新次数。每使用一次刷新，服务端递减此值。客户端在值变为 0 时隐藏刷新按钮。

## 代码引用

### MulliganManager.cs — 刷新按钮显示（行：281）

```csharp
if (numRefreshesAvail == -1)
{
    GameState gameState = GameState.Get();
    global::Player player = (gameState != null)
        ? gameState.GetFriendlySidePlayer() : null;
    if (player != null)
    {
        numRefreshesAvail = player.GetTag(
            GAME_TAG.BACON_NUMBER_HERO_REFRESH_AVAILABLE);
    }
}
this.m_refreshButton.gameObject.SetActive(numRefreshesAvail > 0);
if (numRefreshesAvail > 0)
{
    this.m_WaitAFrameBeforeSendingEventToMulliganRefreshButton =
        this.WaitAFrameBeforeSendingEventToMulliganButton(
            this.m_refreshButton);
    base.StartCoroutine(
        this.m_WaitAFrameBeforeSendingEventToMulliganRefreshButton);
}
```

在 Mulligan 管理器中，延迟读取玩家的 `BACON_NUMBER_HERO_REFRESH_AVAILABLE` tag（初始值 -1 表示未读取）。值 > 0 时显示刷新按钮并启动协程等待下一帧发送事件；值 = 0 时隐藏按钮。

### Player.cs — tag 变更处理（行：1048）

```csharp
if (tag != GAME_TAG.BACON_NUMBER_HERO_REFRESH_AVAILABLE)
{
    return;
}
if (this.IsFriendlySide() && MulliganManager.Get() != null)
{
    MulliganManager.Get()
        .OnFriendlyPlayerNumberRefreshAvailableChanged(change.Value);
}
```

在 Player 的 tag 变更处理中，当 `BACON_NUMBER_HERO_REFRESH_AVAILABLE` 变化且为己方玩家时，通知 MulliganManager 刷新按钮状态。这确保了刷新次数变化能实时反映到 UI。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_LOCKED_MULLIGAN_HERO | 3877 | 同一枚举区间——控制 Mulligan 英雄锁定 | 
| BACON_UNLOCK_MULLIGAN_HERO_ENABLED | 3896 | 同一枚举区间——控制 Mulligan 英雄解锁 | 

## 值语义

**类型**：数值（剩余刷新次数）

| 值 | 含义 |
|----|------|
| 0 | 无可用刷新次数，按钮隐藏 |
| >0 | 可用刷新次数，按钮显示且可点击 |

## dbf

dbf 无记录——此 tag 为纯运行时 tag，由服务端根据玩家特权或对局条件动态设置。
