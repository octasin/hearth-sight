# BACON_CURRENT_COMBAT_PLAYER_ID (2989)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 7 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_CURRENT_COMBAT_PLAYER_ID 存储酒馆战棋中当前正在战斗的玩家 ID。该 tag 同时存储在 FriendlySidePlayer（友好方当前战斗玩家）和 OpposingSidePlayer（对手方当前战斗玩家）实体上，用于战斗阶段的排行榜显示和名称显示。

该 tag 有三个消费场景：

1. **tag 变更触发 UI 刷新**（Player）：当 BACON_CURRENT_COMBAT_PLAYER_ID 变更时，触发三个联动更新——`UpdateNameDisplay()`（刷新名称显示，因为在双人模式中出战玩家的名称需要显示）、`UpdateSwordsDisplay()`（刷新排行榜剑盾图标）、`SwitchedPlayersInCombat()`（双人模式中出战玩家切换后的处理）。

2. **排行榜剑盾图标**（PlayerLeaderboardManager）：`UpdateSwordsDisplay()` 从友好方和对手方的 Player 实体分别读取 BACON_CURRENT_COMBAT_PLAYER_ID，判断当前双方是哪位玩家在战斗，在对应的排行榜队伍 tile 上设置剑盾图标（表示该玩家正在战斗）。

3. **玩家名称获取**（TB_BaconShop）：在获取当前战斗中的玩家名称时读取此 tag——对手方读取 OpposingSidePlayer 的值（如为 0 则回退到 NEXT_OPPONENT_PLAYER_ID），友好方读取 FriendlySidePlayer 的值（如为 0 则回退到 FriendlyPlayerId）。

dbf 中无此 tag 的记录，值完全由服务端管理。

### 值的来源

推测由服务端在进入战斗阶段时根据当前出战的玩家写入对应的 Player 实体。写入方未在客户端代码中。

### 生命周期

每回合进入战斗阶段时由服务端设置。tag 变更时触发 UI 刷新（名称、排行榜剑盾、双人切换）。战斗结束后可能被清除（值变回 0）。

## 代码引用

### Player.cs — tag 变更回调（行：1357-1362）

```csharp
if (tag == GAME_TAG.BACON_CURRENT_COMBAT_PLAYER_ID)
{
	GameState.Get().GetGameEntity().UpdateNameDisplay();
	PlayerLeaderboardManager.Get().UpdateSwordsDisplay();
	(GameState.Get().GetGameEntity() as TB_BaconShop).SwitchedPlayersInCombat();
	return;
}
```

**消费代码**：此 tag 的变更触发了三个联动操作——名称显示刷新、排行榜剑盾更新、双人战斗切换处理。

### PlayerLeaderboardManager.cs — `UpdateSwordsDisplay()`（行：497-517）

```csharp
public void UpdateSwordsDisplay()
{
	if (!GameState.Get().GetGameEntity().IsInBattlegroundsCombatPhase())
	{
		this.HideAllSwordsDisplay();
		return;
	}
	int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_CURRENT_COMBAT_PLAYER_ID);
	int tag2 = GameState.Get().GetOpposingSidePlayer().GetTag(GAME_TAG.BACON_CURRENT_COMBAT_PLAYER_ID);
	foreach (PlayerLeaderboardTeam playerLeaderboardTeam in this.m_teams)
	{
		bool flag = playerLeaderboardTeam.IsPlayerOnTeam(tag2);
		bool flag2 = playerLeaderboardTeam.IsPlayerOnTeam(tag);
		if (flag)
		{
			playerLeaderboardTeam.SetSwordsIconActive(flag, tag2);
		}
		else if (flag2)
		{
			playerLeaderboardTeam.SetSwordsIconActive(flag2, tag);
		}
		// ...
	}
}
```

**消费代码**：从友好方和对手方分别读取当前战斗玩家 ID，在对应的排行榜队伍上激活剑盾图标（优先显示对手方，其次友好方）。非战斗阶段直接隐藏所有剑盾。

### TB_BaconShop.cs — 获取战斗中玩家名称（行：1842-1859）

```csharp
if (!this.IsCustomGameModeAIHero())
{
	int num;
	if (side == global::Player.Side.OPPOSING)
	{
		num = GameState.Get().GetOpposingSidePlayer().GetTag(GAME_TAG.BACON_CURRENT_COMBAT_PLAYER_ID);
		if (num == 0)
		{
			num = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);
		}
	}
	else
	{
		num = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_CURRENT_COMBAT_PLAYER_ID);
		if (num == 0)
		{
			num = GameState.Get().GetFriendlyPlayerId();
		}
	}
	return this.GetBestNameForPlayer(num);
}
```

**消费代码**：根据 side 参数（对手/友好）选择对应的来源读取当前战斗玩家 ID。对手方回退链：BACON_CURRENT_COMBAT_PLAYER_ID（OpposingSidePlayer）→ NEXT_OPPONENT_PLAYER_ID。友好方回退链：BACON_CURRENT_COMBAT_PLAYER_ID（FriendlySidePlayer）→ FriendlyPlayerId。

### TB_BaconShop.cs — 双人教程/战斗逻辑（行：1393-1394）

```csharp
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_CURRENT_COMBAT_PLAYER_ID);
int tag2 = GameState.Get().GetOpposingSidePlayer().GetTag(GAME_TAG.BACON_CURRENT_COMBAT_PLAYER_ID);
```

**关联代码**：在双人模式的战斗教程和英雄交换逻辑中读取当前双方战斗玩家 ID（结合 BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT 使用）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT | 2975 | 同 TB_BaconShop 战斗逻辑——与 BACON_CURRENT_COMBAT_PLAYER_ID 一起用于判断双人战斗中是否需要展示英雄交换教程 |
| NEXT_OPPONENT_PLAYER_ID | 1360 | TB_BaconShop 名称获取中作为回退值——当 OpposingSidePlayer 的 BACON_CURRENT_COMBAT_PLAYER_ID 为 0 时使用 |

## 值语义

**类型**：整数（playerId）

分别存储在 FriendlySidePlayer 和 OpposingSidePlayer 上：

| 值 | 含义 |
|----|------|
| 0 | 无玩家正在战斗（非战斗阶段） |
| >0 | 当前正在战斗的玩家 ID |
