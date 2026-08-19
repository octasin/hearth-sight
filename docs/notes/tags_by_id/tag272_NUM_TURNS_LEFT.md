# NUM_TURNS_LEFT (272)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 6 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

NUM_TURNS_LEFT 是挂在 Player 上的计数器 tag，表示该玩家剩余的额外回合数。正常对局中值为 1（当前回合），当有"额外回合"效果（如任务、某些传说卡牌）时值增大。大于 1 表示玩家有额外回合即将到来。

客户端在两个位置读取：
1. **EndTurnButton**：通过 `HasExtraTurn()` / `OpponentHasExtraTurn()` 判断是否显示"额外回合"按钮文本——`GetTag(NUM_TURNS_LEFT) > 1` 表示有额外回合。
2. **Player.OnFriendlyPlayerTagChanged / OnOpposingPlayerTagChanged**：监听 tag 变化，当值从 ≥2 变为 1 时通知 TurnStartManager 触发额外回合动画（`NotifyOfExtraTurn`）；当值从 ≥2 继续增大时通知有新额外回合到来。

写入方未在客户端代码中——值由服务端在回合切换和维护。

### 值的来源

服务端写入。正常值为 1；获得额外回合时递增；每消耗一个额外回合时递减。

### 生命周期

随回合进程变化。玩家获得额外回合时递增，回合结束时递减。当值回到 1 时，表示这是最后一个剩余回合。

## 代码引用

### EndTurnButton.cs — `HasExtraTurn()`（行：498-501）

```csharp
private bool HasExtraTurn()
{
    return GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NUM_TURNS_LEFT) > 1;
}
```

判断己方是否有额外回合。若 NUM_TURNS_LEFT > 1，按钮可能显示"额外回合"而非"结束回合"。

### EndTurnButton.cs — `OpponentHasExtraTurn()`（行：504-507）

```csharp
private bool OpponentHasExtraTurn()
{
    return GameState.Get().GetOpposingSidePlayer().GetTag(GAME_TAG.NUM_TURNS_LEFT) > 1;
}
```

判断对方是否有额外回合。用于对手回合的按钮文本显示。

### Player.cs — `OnFriendlyPlayerTagChanged()`（行：1505-1524）

```csharp
if (tag != GAME_TAG.NUM_TURNS_LEFT)
{
    return;
}
TurnStartManager turnStartManager = TurnStartManager.Get();
if (!(turnStartManager != null))
{
    return;
}
Spell extraTurnSpell = turnStartManager.GetExtraTurnSpell(true);
if (change.oldValue >= 2 && change.newValue == 1)
{
    turnStartManager.NotifyOfExtraTurn(extraTurnSpell, true, true);
}
if (change.newValue >= 2 && change.newValue > change.oldValue)
{
    turnStartManager.NotifyOfExtraTurn(extraTurnSpell, false, true);
    return;
}
```

己方 NUM_TURNS_LEFT 变更处理：(1) old≥2→new=1：从额外回合进入最后一个回合，调用 `NotifyOfExtraTurn(spell, true, true)` 播放在自己回合播放的额外回合动画；(2) new≥2 且增加：获得了新的额外回合，调用 `NotifyOfExtraTurn(spell, false, true)`。

### Player.cs — `OnOpposingPlayerTagChanged()`（行：1755-1760）

对手 NUM_TURNS_LEFT 变更时同样通知 TurnStartManager，触发对应的对手额外回合视觉效果。

## dbf 数据

无 dbf 记录——NUM_TURNS_LEFT 是纯运行时 Player tag。

## 值语义

**类型**：整数计数器（≥ 1）。1 = 当前是最后一个/唯一回合；2+ = 还有额外回合。值越大表示剩余的额外回合越多。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| RESOURCES_USED | 18 | 同属 OnFriendlyPlayerTagChanged 中的相邻处理分支 |
| RESOURCES | 16 | 同属 tag 变更比较链中的相邻 tag |
