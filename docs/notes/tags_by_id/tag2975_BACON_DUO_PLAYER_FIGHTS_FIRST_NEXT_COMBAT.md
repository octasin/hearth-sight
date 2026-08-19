# BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT (2975)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 6 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT 标记酒馆战棋双人模式中哪位玩家在下回合战斗中先出手（先攻打对手）。该 tag 存储在玩家实体（Player）上，用于决定双人模式战斗顺序相关的 UI 视觉效果和教程提示。

该 tag 有三个消费场景：

1. **标签变更实时更新**（Entity）：在 Entity 的 tag 变更回调中（两个位置——行 413 的增量更新 switch 和行 2960 的初始化加载循环），此 tag 的变更触发 `SetRealTimePlayerFightsFirst()` 方法，将"先手"状态更新到 UI 可见的实时属性。

2. **排行榜困惑特效**（PlayerLeaderboardManager）：在 `UpdateSwordsAndTeammateWobble()` 中使用此 tag 判断哪些玩家会触发"困惑"（dizzy/wobble）视觉特效——当双人配对中一方的对手发生变化时，先手/后手的切换会触发队友的困惑动画。

3. **双人教程提示**（TB_BaconShop）：在战斗阶段，读取此 tag 并结合当前战斗的玩家 ID 判断是否需要播放"英雄交换"（HERO_SWAP）的教程提示——当玩家是先手但当前战斗的是队友，或玩家是后手但当前战斗的是自己时触发。

dbf 中无此 tag 的记录，值为运行时由服务端在每回合战斗前动态设置。

### 值的来源

推测由服务端在每回合战斗阶段前根据双人战斗顺序规则写入玩家实体。写入方未在客户端代码中。

### 生命周期

每回合战斗前由服务端写入，战斗结束后可能被清除或更新。在 tag 变更时触发实时属性更新、排行榜视觉特效、以及双人教程提示。

## 代码引用

### Entity.cs — tag 变更回调（增量更新）（行：413-425）

```csharp
else if (tag <= GAME_TAG.BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT)
{
	if (tag == GAME_TAG.VENOMOUS)
	{
		this.SetRealTimeIsVenomous(change.Value);
		return;
	}
	if (tag != GAME_TAG.BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT)
	{
		return;
	}
	this.SetRealTimePlayerFightsFirst(change.Value);
	return;
}
```

**消费代码**：在实体的增量 tag 变更处理中（当收到单个 tag 变更通知时），BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT 的变更触发 `SetRealTimePlayerFightsFirst()`。与 VENOMOUS 在同一 switch case 中。

### Entity.cs — tag 初始化加载循环（行：2960-2981）

```csharp
else if (name <= GAME_TAG.BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT)
{
	if (name == GAME_TAG.CARD_ALTERNATE_COST)
	{
		TAG_CARD_ALTERNATE_COST value = (TAG_CARD_ALTERNATE_COST)tag.Value;
		this.SetRealTimeCardCostsHealth(value == TAG_CARD_ALTERNATE_COST.HEALTH || value == TAG_CARD_ALTERNATE_COST.OPPONENTS_HEALTH);
		// ...
		continue;
	}
	if (name == GAME_TAG.VENOMOUS)
	{
		this.SetRealTimeIsVenomous(tag.Value);
		continue;
	}
	if (name != GAME_TAG.BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT)
	{
		continue;
	}
	this.SetRealTimePlayerFightsFirst(tag.Value);
	continue;
}
```

**消费代码**：在实体的全量 tag 初始化加载循环中，同样的处理逻辑——BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT 触发 `SetRealTimePlayerFightsFirst()`。与 CARD_ALTERNATE_COST、VENOMOUS 在同一层级。

### PlayerLeaderboardManager.cs — 排行榜困惑特效（行：525-539）

```csharp
int tag3 = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);
int playerId = GameState.Get().GetFriendlySidePlayer().GetPlayerId();
bool flag3 = GameState.Get().GetFriendlySidePlayer().HasTag(GAME_TAG.BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT);
bool flag4 = tag2 != tag3;
bool flag5 = (tag != playerId && flag3) || (tag == playerId && !flag3);
foreach (PlayerLeaderboardTeam playerLeaderboardTeam2 in this.m_teams)
{
	bool flag6 = playerLeaderboardTeam2.IsPlayerOnTeam(tag2);
	bool flag7 = playerLeaderboardTeam2.IsPlayerOnTeam(tag);
	if (flag4 && flag6)
	{
		playerLeaderboardTeam2.ActivateDizzyEffectOnPlayerTeammate(tag2);
	}
	else if (flag5 && flag7)
	{
		playerLeaderboardTeam2.ActivateDizzyEffectOnPlayerTeammate(tag);
	}
}
```

**消费代码**：`flag3` 存储友好方玩家是否是先手。`flag5` 的复杂逻辑：(tag != playerId && flag3) \|\| (tag == playerId && !flag3)——当先手玩家的对手变化时，或后手玩家自身变化时，触发队友困惑特效。

### TB_BaconShop.cs — 双人教程提示（行：1393-1407）

```csharp
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_CURRENT_COMBAT_PLAYER_ID);
int tag2 = GameState.Get().GetOpposingSidePlayer().GetTag(GAME_TAG.BACON_CURRENT_COMBAT_PLAYER_ID);
int tag3 = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);
int playerId = GameState.Get().GetFriendlySidePlayer().GetPlayerId();
bool flag = GameState.Get().GetFriendlySidePlayer().HasTag(GAME_TAG.BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT);
bool flag2 = tag2 != tag3 && tag2 > 0;
if ((tag != playerId && flag) || (tag == playerId && !flag))
{
	this.PlayDuosTutorial(DuosPopupTutorial.DUOS_TUTORIALS.HERO_SWAP, null, this.GetFriendlyHeroActor(), null, global::Player.Side.NEUTRAL);
	return;
}
```

**消费代码**：`flag` 读取 BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT。触发教程的条件为：玩家是先手但当前战斗的不是自己（tag != playerId && flag），或玩家是后手但当前战斗的是自己（tag == playerId && !flag）——这两种情况意味着英雄位置发生了交换，需要向玩家展示教程说明。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_CURRENT_COMBAT_PLAYER_ID | 2989 | TB_BaconShop 教程逻辑中同时使用——标识当前战斗中出战的玩家 |
| NEXT_OPPONENT_PLAYER_ID | 1360 | PlayerLeaderboardManager 困惑特效中使用——标识下一个对手 |

## 值语义

**类型**：整数（用作布尔）

| 值 | 含义 |
|----|------|
| 0 | 当前玩家在下回合战斗中后手出击 |
| ≠0 | 当前玩家在下回合战斗中先手出击 |
