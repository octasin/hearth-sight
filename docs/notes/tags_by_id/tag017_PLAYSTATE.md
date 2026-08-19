# PLAYSTATE (17)

> **Tier 1** | `_classify.py` → depth: deep | in_index: true, ref_types: [GetTag], 7 files, 11 call sites
> dbf: 0 records | card_tag: 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

PLAYSTATE 是玩家实体的对局状态 tag，记录玩家在对局中的当前阶段和最终结果。它附着在 Player entity 上（非卡牌），由服务端在游戏流程推进时设置，客户端负责响应状态变更。

游戏流程中的典型状态转换：`INVALID`(0) → `PLAYING`(1) → `WINNING`(2) / `LOSING`(3) → `WON`(4) / `LOST`(5) / `TIED`(6)。此外还有两个非正常流程状态：`DISCONNECTED`(7)（对手掉线）和 `CONCEDED`(8)（认输）。

客户端通过三个核心判断函数来区分状态阶段：

- **`GameUtils.IsGameOverTag()`**（GameUtils.cs:1423）：判断我方队长（`IsTeamLeader`）的 PLAYSTATE 是否为 `WON`/`LOST`/`TIED`（4-6）——即对局已结束。`PreprocessRealTimeTagChange` 和 `PreprocessTagChange` 中皆以此函数决定是否触发对局结束流程。
- **`GameUtils.IsPreGameOverPlayState()`**（GameUtils.cs:1409）：判断是否为 `WINNING`/`LOSING`/`DISCONNECTED`/`CONCEDED`（`playState - WINNING <= 1` 或 `playState - DISCONNECTED <= 1`），即处于"即将结束"的阶段。`Player.OnRealTimeTagChanged` 中捕获此阶段的状态值，供 `EndGameScreen` 后续判断结束类型。
- **`GameUtils.IsFriendlyConcede()`**（GameUtils.cs:1427）：判断是否为我方玩家的 CONCEDED 事件（tag==17, entity is friendly player, value==8）。

### 值的来源

纯运行时 tag，由服务端在对局各阶段设定。客户端无 SetTag 调用——所有值通过 `Network.HistTagChange` 或 `TagDelta` 从服务端下发。

### 生命周期

- **设置**：服务端在对局状态切换时（游戏开始、胜负判定、掉线检测、认输）下发
- **读取**：两路处理——
  - 实时路径：`GameState.PreprocessRealTimeTagChange()` → `Player.OnRealTimeTagChanged()`
  - 批量路径：`GameState.PreprocessTagChange()` → `Player.OnTagChanged()` → `OnOpposingPlayerTagChanged()`
- **变化**：对局进行中会持续变化（`INVALID` → `PLAYING` → `WINNING`/`LOSING` → `WON`/`LOST`/`TIED` / `CONCEDED` / `DISCONNECTED`），达到终态后不再变化
- **响应**：客户端各系统根据 PLAYSTATE 值执行不同行为——触发游戏结束流程、播放认输表情、显示掉线通知、切换英雄卡牌、决定佣兵终局法术目标、隐藏奥秘区卡牌、教程结算界面显示

## 代码引用

### Tags.cs — `DebugTag()`（行：23）

```csharp
GAME_TAG game_TAG = (GAME_TAG)tag;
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
    // ...
}
// ...
IL_F9:
try
{
    TAG_PLAYSTATE tag_PLAYSTATE = (TAG_PLAYSTATE)val;
    arg2 = tag_PLAYSTATE.ToString();
    goto IL_1DA;
}
catch (Exception)
{
    goto IL_1DA;
}
```

`DebugTag()` 将 tag ID 和 value 转为可读字符串。PLAYSTATE 的值被转为 `TAG_PLAYSTATE` 枚举名（如 `PLAYING`、`WON`）。

### GameState.cs — `PreprocessRealTimeTagChange()`（行：1366）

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

实时 tag 变更预处理。当 PLAYSTATE 变更且 `IsGameOverTag()` 为 true（即我方队长且值为 WON/LOST/TIED）时，调用 `OnRealTimeGameOver()` 触发实时游戏结束流程。CANT_PLAY（231）和 WAIT_FOR_PLAYER_RECONNECT_PERIOD（860）是同一方法中的同级分支。

### GameState.cs — `PreprocessTagChange()`（行：1493）

```csharp
private void PreprocessTagChange(global::Entity entity, TagDelta change)
{
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.TURN)
    {
        if (tag != GAME_TAG.PLAYSTATE)
        {
            if (tag != GAME_TAG.TURN)
            {
                return;
            }
            this.OnTurnChanged(change.oldValue, change.newValue);
            return;
        }
        else if (GameUtils.IsGameOverTag((global::Player)entity, change.tag, change.newValue))
        {
            this.OnGameOver((TAG_PLAYSTATE)change.newValue);
        }
    }
    // ...
}
```

批量 tag 变更预处理。与实时路径对称，当 PLAYSTATE 变更且 `IsGameOverTag()` 为 true 时调用 `OnGameOver()`（将新值转为 `TAG_PLAYSTATE` 传入），驱动标准游戏结束流程。TURN（20）是本分支中唯一的同级 tag。

### Player.cs — `OnRealTimeTagChanged()`（行：1022）

```csharp
public override void OnRealTimeTagChanged(Network.HistTagChange change)
{
    GAME_TAG tag = (GAME_TAG)change.Tag;
    if (tag <= GAME_TAG.COMBO_ACTIVE)
    {
        if (tag != GAME_TAG.PLAYSTATE)
        {
            if (tag != GAME_TAG.COMBO_ACTIVE)
            {
                return;
            }
            this.SetRealTimeComboActive(change.Value);
            return;
        }
        else
        {
            TAG_PLAYSTATE value = (TAG_PLAYSTATE)change.Value;
            if (GameUtils.IsPreGameOverPlayState(value))
            {
                this.m_preGameOverPlayState = value;
                return;
            }
        }
    }
    // ...
}
```

玩家实体收到实时 tag 变更。若 PLAYSTATE 处于 `WINNING`/`LOSING`/`DISCONNECTED`/`CONCEDED`（即 `IsPreGameOverPlayState` 为 true），将状态存入 `m_preGameOverPlayState` 字段——后续 `EndGameScreen` 通过 `GetPreGameOverPlayState()` 读取此值来判断是否为认输/掉线导致的结束。

### Player.cs — `OnTagChanged()`（行：1089）

```csharp
public override void OnTagChanged(TagDelta change)
{
    // ... OnFriendlyPlayerTagChanged / OnOpposingPlayerTagChanged ...
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.OVERRIDE_EMOTE_5)
    {
        // ...
        if (tag <= GAME_TAG.CURRENT_PLAYER)
        {
            if (tag != GAME_TAG.PLAYSTATE)
            {
                if (tag != GAME_TAG.CURRENT_PLAYER)
                {
                    return;
                }
                // ... CURRENT_PLAYER handling ...
            }
            else
            {
                if (change.newValue == 8)
                {
                    this.PlayConcedeEmote();
                    return;
                }
                return;
            }
        }
        // ...
    }
    // ...
}
```

批量 tag 变更处理。PLAYSTATE 分支中只特殊处理值为 8（CONCEDED）的情况——播放认输表情 `PlayConcedeEmote()`。其余值不做额外处理，因为游戏结束判定已在 `GameState.PreprocessTagChange()` 中完成。

### Player.cs — `OnOpposingPlayerTagChanged()`（行：1751）

```csharp
private void OnOpposingPlayerTagChanged(TagDelta change)
{
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.NUM_TURNS_LEFT)
    {
        if (tag != GAME_TAG.PLAYSTATE)
        {
            if (tag != GAME_TAG.RESOURCES)
            {
                if (tag != GAME_TAG.NUM_TURNS_LEFT)
                {
                    return;
                }
                // ... NUM_TURNS_LEFT handling ...
            }
            else if (change.newValue > change.oldValue)
            {
                GameState.Get().GetGameEntity().NotifyOfEnemyManaCrystalSpawned();
                return;
            }
        }
        else if (change.newValue == 7)
        {
            NotificationManager.Get().CreateInnkeeperQuote(
                UserAttentionBlocker.NONE,
                GameStrings.Get("VO_ANNOUNCER_DISCONNECT_45"),
                "VO_ANNOUNCER_DISCONNECT_45.prefab:911a83eb9ad91fc41acf1aca808c5e5a",
                0f, null, false);
            return;
        }
    }
    // ...
}
```

对手玩家 tag 变更处理。PLAYSTATE 分支中只特殊处理值为 7（DISCONNECTED）的情况——弹出酒馆老板"对手断线"语音提示。RESOURCES（26）和 NUM_TURNS_LEFT（272）是同一方法中同级的其他 tag。

### HeroCardSwitcher.cs — 行：78

```csharp
TAG_PLAYSTATE tag = gameState.GetFriendlySidePlayer().GetTag<TAG_PLAYSTATE>(GAME_TAG.PLAYSTATE);
if (this.ShouldDoReplace(gameState.GetCreateGamePhase(), tag))
{
    this.DoReplace();
    return;
}
```

英雄卡牌切换器读取我方玩家的 PLAYSTATE，与游戏创建阶段一起传入 `ShouldDoReplace()` 判断是否执行英雄卡牌替换。具体条件由 `ShouldDoReplace()` 内部逻辑决定（该方法的实现未在索引文件中），但从名称推断 PLAYSTATE 值会影响替换时机——例如在特定游戏状态下才允许替换。

### MercenariesEndOfGameSpell.cs — `AddPowerTargets()`（行：22, 26）

```csharp
public override bool AddPowerTargets()
{
    if (GameState.Get().GetOpposingSidePlayer().GetTag<TAG_PLAYSTATE>(GAME_TAG.PLAYSTATE) != TAG_PLAYSTATE.WON)
    {
        this.AddPowerTargets_FromActorsInPlay(Player.Side.OPPOSING);
    }
    if (GameState.Get().GetFriendlySidePlayer().GetTag<TAG_PLAYSTATE>(GAME_TAG.PLAYSTATE) != TAG_PLAYSTATE.WON)
    {
        this.AddPowerTargets_FromActorsInPlay(Player.Side.FRIENDLY);
    }
    return true;
}
```

佣兵模式终局法术选择目标时，检查双方玩家的 PLAYSTATE：若某方不是 WON 状态，则从该方场上角色中收集法术目标。这确保了在游戏结果已判定后，胜利方场上角色不被作为目标。

### TutorialProgressScreen.cs — 行：83

```csharp
private IEnumerator StartTutorialProgressOnWidgetReady()
{
    while (!this.m_widgetReady)
    {
        yield return null;
    }
    if (SceneMgr.Get().GetMode() == SceneMgr.Mode.GAMEPLAY)
    {
        if (GameState.Get().GetFriendlySidePlayer().GetTag<TAG_PLAYSTATE>(GAME_TAG.PLAYSTATE) == TAG_PLAYSTATE.WON)
        {
            GameState.Get().GetOpposingSidePlayer().GetHeroCard()
                .GetActorSpell(SpellType.ENDGAME_LOSE_ENEMY, true)
                .ActivateState(SpellStateType.DEATH);
        }
        this.BroadcastPopupRootVisualControllerMessage("CODE_GAME");
        Gameplay.Get().RemoveGamePlayNameBannerPhone();
    }
    // ...
}
```

教程进度界面。若当前在游戏模式且我方 PLAYSTATE 为 WON，则激活对手英雄的 `ENDGAME_LOSE_ENEMY` 法术（败北特效动画），这是教程胜利画面的视觉反馈。

### ZoneSecret.cs — `OnGameOver()`（行：632）

```csharp
private void OnGameOver(TAG_PLAYSTATE playState, object userData)
{
    Player controller = base.GetController();
    if (controller == null)
    {
        return;
    }
    if (controller.GetTag<TAG_PLAYSTATE>(GAME_TAG.PLAYSTATE) == TAG_PLAYSTATE.WON)
    {
        return;
    }
    for (int i = 0; i < this.m_cards.Count; i++)
    {
        Card card = this.m_cards[i];
        if (!(card == null) && this.CanAnimateCard(card))
        {
            card.HideCard();
        }
    }
}
```

奥秘区在对局结束时的行为：若控制方玩家 PLAYSTATE 为 WON（胜利），则不隐藏奥秘卡牌（保持展示）；否则（失败、平局等）将所有可动画的奥秘卡牌隐藏。

### GameUtils.cs — `IsGameOverTag()` / `IsPreGameOverPlayState()` / `IsFriendlyConcede()`（行：1409-1435）

```csharp
public static bool IsPreGameOverPlayState(TAG_PLAYSTATE playState)
{
    return playState - TAG_PLAYSTATE.WINNING <= 1 || playState - TAG_PLAYSTATE.DISCONNECTED <= 1;
}

public static bool IsGameOverTag(global::Player player, int tag, int val)
{
    return player != null && tag == 17 && player.IsFriendlySide()
        && player.IsTeamLeader() && val - 4 <= 2;
}

public static bool IsFriendlyConcede(Network.HistTagChange tagChange)
{
    if (tagChange.Tag != 17)
    {
        return false;
    }
    global::Player player = GameState.Get().GetEntity(tagChange.Entity) as global::Player;
    return player != null && player.IsFriendlySide() && tagChange.Value == 8;
}
```

这三个方法是 PLAYSTATE 语义的核心判断入口。注意 `IsGameOverTag` 和 `IsFriendlyConcede` 中使用硬编码的 `tag == 17` / `tagChange.Tag != 17` 而非 `GAME_TAG.PLAYSTATE`，因此未出现在 tag index 中。

`IsPreGameOverPlayState` 覆盖 WINNING(2)、LOSING(3)、DISCONNECTED(7)、CONCEDED(8)——排除了 WON/LOST/TIED 这三个终态。
`IsGameOverTag` 需要同时满足：tag 为 17、我方可控、是队长（排除组队模式中非队长）、值为 4-6（WON/LOST/TIED）。
`IsFriendlyConcede` 专判我方认输（tag 为 17、我方、值为 8）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| STEP | 19 | 同为实体状态枚举 tag，`Tags.DebugTag()` 中并列处理（enum→string） |
| TURN | 20 | `GameState.PreprocessTagChange()` 中与 PLAYSTATE 共存于同一 `tag <= TURN` 分支 |
| CURRENT_PLAYER | 23 | `Player.OnTagChanged()` 中与 PLAYSTATE 并列于同一内层分支 |
| RESOURCES | 26 | `Player.OnOpposingPlayerTagChanged()` 中与 PLAYSTATE 并列于同一 `tag <= NUM_TURNS_LEFT` 分支 |
| CANT_PLAY | 231 | `GameState.PreprocessRealTimeTagChange()` 中与 PLAYSTATE 共同处理——三个 tag 独占该方法（其余直接 return） |
| COMBO_ACTIVE | 266 | `Player.OnRealTimeTagChanged()` 中与 PLAYSTATE 并列于同一 `tag <= COMBO_ACTIVE` 分支 |
| NUM_TURNS_LEFT | 272 | `Player.OnOpposingPlayerTagChanged()` 中与 PLAYSTATE 同属 `tag <= NUM_TURNS_LEFT` 分支的第三个 tag |
| TEMP_RESOURCES | 295 | `Player.OnRealTimeTagChanged()` 外层的 else 分支中与 PLAYSTATE 并列处理 |
| WAIT_FOR_PLAYER_RECONNECT_PERIOD | 860 | `GameState.PreprocessRealTimeTagChange()` 中与 PLAYSTATE / CANT_PLAY 共同构成该方法仅有的三个处理 tag |

## 值语义

**类型**：枚举（TAG_PLAYSTATE）

| 值 | 枚举名 | 含义 |
|----|--------|------|
| 0 | INVALID | 初始/无效状态 |
| 1 | PLAYING | 对局进行中 |
| 2 | WINNING | 即将胜利——触发游戏结束动画前 |
| 3 | LOSING | 即将失败——触发游戏结束动画前 |
| 4 | WON | 最终胜利——触发 `OnGameOver()` |
| 5 | LOST | 最终失败——触发 `OnGameOver()` |
| 6 | TIED | 平局——触发 `OnGameOver()` |
| 7 | DISCONNECTED | 对手掉线——客户端弹出断线提示 |
| 8 | CONCEDED | 认输——客户端播放认输表情 |

## dbf

dbf 无记录——纯运行时 tag，值完全由服务端在对局中动态设定。
