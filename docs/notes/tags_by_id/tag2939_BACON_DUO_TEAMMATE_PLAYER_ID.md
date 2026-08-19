# BACON_DUO_TEAMMATE_PLAYER_ID (2939)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 9 files, 16 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_DUO_TEAMMATE_PLAYER_ID 存储酒馆战棋双人模式中当前玩家的队友玩家 ID。该 tag 位于 FriendlySidePlayer（友好方玩家实体）上，值是一个整数 playerId，用于在双人对战中标识队友身份。

该 tag 是双人模式中"谁是队友"的核心标识——几乎所有需要知道队友身份的逻辑都通过读取这个 tag 来完成。消费场景覆盖以下子系统：

**队友英雄查找**（TB_BaconShop）：
- `GetFriendlyTeammateHeroEntity()` 读取 BACON_DUO_TEAMMATE_PLAYER_ID 获取队友 ID，然后遍历 PlayerInfoMap 找到该 ID 对应的玩家英雄实体。这是双人模式获取队友信息的标准入口。
- `GetBestNameForPlayer()` 用于流媒体模式下判断玩家是否是队友（flag = playerId == BACON_DUO_TEAMMATE_PLAYER_ID ?）。

**宠物系统**（BaconBoard, PetControllerGame, PetGameplayManager）：
- BaconBoard 在加载棋盘皮肤时，使用队友 ID 查找队友的宠物（`TryGetPet(tag)`）并替换棋盘角落的宠物装饰。
- PetControllerGame 的 `IsTeammate()` 方法通过比较宠物所属玩家的 playerId 与 BACON_DUO_TEAMMATE_PLAYER_ID 来判断该宠物是否是队友的。
- PetGameplayManager 的 `UpdateBaconTeammate()` 将队友 playerId 存入 `m_currentBaconTeammatePlayerId` 并加载队友宠物对象。

**表情/屏蔽系统**（EnemyEmoteHandler, Gameplay）：
- `AnyOpponentSquelched()` 遍历屏蔽列表时跳过队友（`tag != keyValuePair.Key`），确保屏蔽对手不会屏蔽队友。
- `IsTeamamteSquelched()` 直接检查队友是否被单独屏蔽。
- 点击 squad 表情时判断是屏蔽/解屏蔽队友。
- Gameplay 中收到 ping 通知时，如果 ping 来源被屏蔽（队友 ID 在屏蔽列表中），则忽略该 ping。

**换牌阶段**（MulliganManager）：
- 双人模式换牌等待阶段读取队友 ID（`teammateId`），用于等待队友完成换牌。

**排行榜卡片渲染**（PlayerLeaderboardCard）：
- `RefreshTileVisuals()` 读取 BACON_DUO_TEAMMATE_PLAYER_ID 和当前 tile 的 PLAYER_ID 比较，判断是否渲染双人共享边框效果。

**队友科技等级显示**（TeammateGameModeButtonViewer）：
- `GetTeammateTechLevelInt()` 通过队友 ID 查找队友英雄的实时科技等级，显示在 UI 上。

**最近玩家**（Gameplay）：
- 双人模式结束时，通过 BACON_DUO_TEAMMATE_PLAYER_ID 识别队友并将其添加到最近玩家列表（`CURRENT_TEAMMATE`）。

dbf 中无此 tag 的记录，值完全由服务端在双人模式对局中管理。

### 值的来源

推测由服务端在对局匹配/初始化时写入 FriendlySidePlayer 实体。写入方未在客户端代码中。

### 生命周期

对局开始后由服务端设置，对局中不变化（队友在对局内不变）。在所有需要识别队友的场景中被读取：棋盘渲染、宠物加载、表情管理、换牌阶段、排行榜、科技等级显示、对局结束时的最近玩家记录。

## 代码引用

以下按子系统组织。

### 队友英雄查找

#### TB_BaconShop.cs — `GetFriendlyTeammateHeroEntity()`（行：632-647）

```csharp
public override global::Entity GetFriendlyTeammateHeroEntity()
{
	if (!GameMgr.Get().IsBattlegroundDuoGame())
	{
		return null;
	}
	int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
	foreach (global::SharedPlayerInfo sharedPlayerInfo in GameState.Get().GetPlayerInfoMap().Values)
	{
		if (sharedPlayerInfo.GetPlayerId() == tag)
		{
			return sharedPlayerInfo.GetPlayerHero();
		}
	}
	return null;
}
```

**消费代码**：标准队友查找模式——读取 BACON_DUO_TEAMMATE_PLAYER_ID 获取队友 playerId，然后在 PlayerInfoMap 中匹配。非双人模式直接返回 null。

#### TB_BaconShop.cs — `GetBestNameForPlayer()`（行：1785-1798）

```csharp
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
// ...
if (flag)  // flag = playerId is friendly side
{
	if (@bool || text == null)
	{
		return GameStrings.Get("GAMEPLAY_HIDDEN_PLAYER_NAME");
	}
	return text;
}
```

**关联代码**：流媒体模式下，队友通过 BACON_DUO_TEAMMATE_PLAYER_ID 被识别为友好方，名称可以显示（而非隐藏）。

### 宠物系统

#### BaconBoard.cs — 棋盘皮肤加载（行：439-457）

```csharp
if (side == Player.Side.TEAMMATE_FRIENDLY && !isCombat)
{
	int tag = localSidePlayer.GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
	PetControllerGame petControllerGame;
	PetGameplayManager.Get().TryGetPet(tag, out petControllerGame);
	if (petControllerGame != null)
	{
		PetVariantDbfRecord record2 = GameDbf.PetVariant.GetRecord(petControllerGame.PetVariantId);
		if (record2 != null)
		{
			CornerReplacementPetType cornerId = (CornerReplacementPetType)record2.CornerId;
			BaconBoardSkinCorner baconBoardSkinCorner = this.m_FullBoardSkin.m_TeammateTavernInstance.ReplaceCornerForPet(CornerReplacementPosition.BOTTOM_LEFT, cornerId);
			// ...
		}
	}
}
```

**消费代码**：在购物阶段的 TEAMMATE_FRIENDLY 侧，用队友 playerId 查找队友宠物，替换棋盘左下角的宠物装饰。

#### BaconBoard.cs — 战斗阶段宠物（行：700-713）

```csharp
int tag2 = friendlySidePlayer.GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
PetVariantDbfRecord record2 = GameDbf.PetVariant.GetRecord(friendlySidePlayer.GetTag(GAME_TAG.PET_VARIANT_ID));
PetControllerGame petControllerGame2;
if (GameMgr.Get().IsBattlegroundDuoGame() && record2 == null && PetGameplayManager.Get().TryGetPet(tag2, out petControllerGame2))
{
	PetVariantDbfRecord record3 = GameDbf.PetVariant.GetRecord(petControllerGame2.PetVariantId);
	this.m_teammateCombatPetCornerAssetHandle = CornerReplacementConfig.Get().GetBaconPetCornerAssetHandle(...);
	// ...
}
```

**消费代码**：双人模式战斗阶段，当友好方自己没有宠物记录时，回退使用队友的宠物装饰。tag2 用于通过 TryGetPet 查找队友宠物。

#### PetControllerGame.cs — `IsTeammate()`（行：92-103）

```csharp
Player friendlySidePlayer = GameState.Get().GetFriendlySidePlayer();
if (friendlySidePlayer.HasTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID))
{
	int tag = friendlySidePlayer.GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
	return base.PlayerId == tag;
}
return false;
```

**消费代码**：判断当前宠物实体是否属于队友。先检查 HasTag（队友存在），再比较 playerId。

#### PetGameplayManager.cs — `UpdateBaconTeammate()`（行：185-201）

```csharp
public void UpdateBaconTeammate()
{
	Player friendlySidePlayer = GameState.Get().GetFriendlySidePlayer();
	if (friendlySidePlayer == null)
	{
		return;
	}
	this.m_currentBaconTeammatePlayerId = friendlySidePlayer.GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
	PetControllerGame petControllerGame;
	if (this.TryGetPet(this.m_currentBaconTeammatePlayerId, out petControllerGame))
	{
		if (petControllerGame.PetObject != null)
		{
			return;
		}
		petControllerGame.CreatePetObject();
	}
}
```

**消费代码**：将队友 playerId 存入管理器状态 `m_currentBaconTeammatePlayerId`，并为队友宠物创建游戏对象（如果尚未创建）。

### 表情/屏蔽系统

#### EnemyEmoteHandler.cs — `AnyOpponentSquelched()`（行：67-79）

```csharp
private bool AnyOpponentSquelched()
{
	int playerId = GameState.Get().GetCurrentPlayer().GetPlayerId();
	int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
	foreach (KeyValuePair<int, bool> keyValuePair in this.m_squelched)
	{
		if (keyValuePair.Value && tag != keyValuePair.Key && playerId != keyValuePair.Key)
		{
			return true;
		}
	}
	return false;
}
```

**消费代码**：遍历屏蔽列表时，通过 `tag != keyValuePair.Key` 排除队友——队友即使未被屏蔽也不计入"有对手被屏蔽"的判断。

#### EnemyEmoteHandler.cs — `IsTeamamteSquelched()`（行：82-87）

```csharp
private bool IsTeamamteSquelched()
{
	int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
	bool flag;
	return this.m_squelched.TryGetValue(tag, out flag) && flag;
}
```

**消费代码**：直接检查队友 playerId 是否在屏蔽列表中。

#### EnemyEmoteHandler.cs — `DoSquelchClick()`（行：173-189）

```csharp
int playerId = GameState.Get().GetCurrentPlayer().GetPlayerId();
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
if (enemyEmote.m_SquelchTeammate)
{
	// iterate m_squelched, toggle entry where num == tag
}
```

**消费代码**：当点击队友表情时，根据 tag 值在屏蔽列表中找到对应条目并切换屏蔽状态。

### Ping 系统

#### Gameplay.cs — `OnEntityPinged()`（行：1147-1150）

```csharp
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
if (EnemyEmoteHandler.Get() != null && EnemyEmoteHandler.Get().IsSquelched(tag))
{
	return;
}
```

**消费代码**：收到 ping 通知时检查队友是否被屏蔽——如果被屏蔽则忽略该 ping。

### 最近玩家

#### Gameplay.cs — 双人模式最近玩家记录（行：1718-1730）

```csharp
global::Player friendlySidePlayer = GameState.Get().GetFriendlySidePlayer();
foreach (global::SharedPlayerInfo sharedPlayerInfo in playerInfoMap.Values)
{
	if (friendlySidePlayer.GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID) == sharedPlayerInfo.GetPlayerId())
	{
		BnetRecentPlayerMgr.Get().AddRecentPlayer(sharedPlayerInfo.GetBnetPlayer(), BnetRecentPlayerMgr.RecentReason.CURRENT_TEAMMATE);
	}
	else if (friendlySidePlayer.GetPlayerId() != sharedPlayerInfo.GetPlayerId())
	{
		BnetRecentPlayerMgr.Get().AddRecentPlayer(sharedPlayerInfo.GetBnetPlayer(), BnetRecentPlayerMgr.RecentReason.CURRENT_OPPONENT);
	}
}
```

**消费代码**：对局结束时遍历所有玩家，使用 BACON_DUO_TEAMMATE_PLAYER_ID 识别队友并以 `CURRENT_TEAMMATE` 理由添加到最近玩家列表。

### 换牌阶段

#### MulliganManager.cs — 换牌等待（行：3579）

```csharp
int teammateId = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
```

**关联代码**：读取队友 ID 用于双人模式换牌阶段的逻辑判断。

### 排行榜卡片

#### PlayerLeaderboardCard.cs — `RefreshTileVisuals()`（行：266-267）

```csharp
int playerId = GameState.Get().GetFriendlySidePlayer().GetPlayerId();
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
```

**关联代码**：读取队友 ID 和当前玩家 ID 用于渲染排行榜卡片上的双人共享边框效果。

### 队友科技等级

#### TeammateGameModeButtonViewer.cs — `GetTeammateTechLevelInt()`（行：430-434）

```csharp
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_DUO_TEAMMATE_PLAYER_ID);
if (GameState.Get().GetPlayerInfoMap().ContainsKey(tag) && GameState.Get().GetPlayerInfoMap()[tag].GetPlayerHero() != null)
{
	return GameState.Get().GetPlayerInfoMap()[tag].GetPlayerHero().GetRealTimePlayerTechLevel();
}
return 1;
```

**消费代码**：通过队友 ID 在 PlayerInfoMap 中查找队友英雄，读取其实时科技等级用于 UI 显示。队友信息不可得时回退到 1。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ID | 30 | 与 BACON_DUO_TEAMMATE_PLAYER_ID 功能同构——PLAYER_ID 标识自身，BACON_DUO_TEAMMATE_PLAYER_ID 标识队友。多处代码将两者并行使用 |
| PET_VARIANT_ID | 4037 | 棋盘皮肤加载时先用自身 PET_VARIANT_ID，失败时回退使用队友 ID 查找队友宠物 |

## 值语义

**类型**：整数（playerId）

存储在 FriendlySidePlayer 实体上：

| 值 | 含义 |
|----|------|
| 0 / 无此 tag | 非双人模式或队友尚未确定 |
| >0 | 队友玩家 ID——可用于在 PlayerInfoMap 中查找队友信息 |
