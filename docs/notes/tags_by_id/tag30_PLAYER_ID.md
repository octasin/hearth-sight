# PLAYER_ID (30)

## 机制

PLAYER_ID 是玩家标识符——每个玩家在对局中被分配一个唯一的整数 ID。它存在于玩家实体上用于标识玩家身份，同时也存在于卡牌实体上用于关联卡牌与拥有者。

客户端代码中的消费场景覆盖了多个系统：

1. **玩家身份查询**（Player.cs / SharedPlayerInfo.cs）：`GetPlayerId()` 和 `SetPlayerId()` 是直接读写 PLAYER_ID 的封装方法，是最核心的访问接口。

2. **战棋积分面板**（Entity.cs / PlayerLeaderboardManager.cs）：大量战棋 leaderboard 相关代码通过 `GetTag(GAME_TAG.PLAYER_ID)` 获取玩家 ID，用于通知各种玩家事件（科技等级变化、任务完成、英雄伙伴获得等）。PLAYER_ID 在战棋积分面板中充当各系统的玩家定位索引。

3. **玩家匹配/查找**（MulliganManager.cs）：在起手换牌阶段，通过比较卡牌所属的 PLAYER_ID 来匹配卡牌与对应的 SharedPlayerInfo。此处 PLAYER_ID 在卡牌实体上，用于关联卡牌与拥有者。

4. **选择卡牌显示**（ChoiceCardMgr.cs）：在选择卡牌界面中，根据 PLAYER_ID 查找玩家名称并显示在 actor 上。

值的来源：CARD_TAG.json 和 dbf 中均无此 tag 的记录。其值在运行时由游戏系统分配（从游戏常识，标准对局中通常为 1 和 2）。

### 生命周期

tag 存在于玩家实体和卡牌实体上。玩家实体上的值在对局初始化时分配，在整个对局中保持不变。卡牌实体上的值在卡牌创建时设置（关联到拥有者）。客户端通过 SetTag 写入（`Player.SetPlayerId()`），通过 GetTag 频繁读取以定位玩家。

## 代码引用

### Player.cs — `GetPlayerId()` / `SetPlayerId()`（行：311-317）
```csharp
public int GetPlayerId()
{
	return base.GetTag(GAME_TAG.PLAYER_ID);
}

public void SetPlayerId(int playerId)
{
	base.SetTag(GAME_TAG.PLAYER_ID, playerId);
}
```
最核心的封装方法，所有需要获取/设置玩家 ID 的代码都应通过这两个方法。

### SharedPlayerInfo.cs — `GetPlayerId()` / `SetPlayerId()`（行：18-24）
```csharp
public int GetPlayerId()
{
	return base.GetTag(GAME_TAG.PLAYER_ID);
}

public void SetPlayerId(int playerId)
{
	base.SetTag(GAME_TAG.PLAYER_ID, playerId);
}
```
SharedPlayerInfo 中也有一对相同的 Get/Set 封装。

### Entity.cs — 战棋事件通知（行：285, 382, 385, 388）
```csharp
// 科技等级变化通知
int tag2 = base.GetTag(GAME_TAG.PLAYER_ID);
if (tag2 != 0 && change.Value != 0)
{
	this.SetRealTimePlayerTechLevel(change.Value);
	PlayerLeaderboardManager.Get().NotifyPlayerTileEvent(tag2, ...);
}

// 英雄伙伴事件
PlayerLeaderboardManager.Get().NotifyPlayerTileEvent(base.GetTag(GAME_TAG.PLAYER_ID), ...);
```
在战棋模式中，PLAYER_ID 作为 NotifyPlayerTileEvent 的参数，用于定位通知目标玩家。多个战棋事件（科技等级、任务完成、英雄伙伴获得、双倍伙伴等）都遵循此模式。

### MulliganManager.cs — 卡牌匹配玩家（行：3912-3917）
```csharp
int tag = card.GetEntity().GetTag(GAME_TAG.PLAYER_ID);
foreach (global::SharedPlayerInfo sharedPlayerInfo in GameState.Get().GetPlayerInfoMap().Values)
{
	if (tag == sharedPlayerInfo.GetPlayerHero().GetTag(GAME_TAG.PLAYER_ID))
	{
		return sharedPlayerInfo;
	}
}
```
在起手换牌阶段，通过卡牌实体上的 PLAYER_ID 将卡牌与对应的玩家信息匹配。这证明了 PLAYER_ID 也存在于卡牌实体上。

### ChoiceCardMgr.cs — 选择卡牌名称显示（行：968-973）
```csharp
int tag = entity.GetTag(GAME_TAG.PLAYER_ID);
if (tag == 0)
{
	tag = entity.GetTag(GAME_TAG.PLAYER_ID_LOOKUP);
}
actor.SetNameText(GameState.Get().GetGameEntity().GetBestNameForPlayer(tag));
```
发现卡牌时，通过 PLAYER_ID 查找最佳显示名称。如果 PLAYER_ID 为 0，回退到 PLAYER_ID_LOOKUP。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ID_LOOKUP | — | ChoiceCardMgr.cs 中当 PLAYER_ID=0 时的回退方案 |
| TEAM_ID | — | Player.cs 中与 GetPlayerId() 并列的 GetTeamId() 方法 |

注意：PLAYER_ID_LOOKUP 和 TEAM_ID 的 tag ID 未在本文档中确定。

## 值语义

**类型**：数值（玩家标识符）

| 值 | 含义 |
|----|------|
| 0 | 未初始化或未知玩家 |
| 1 | 玩家 1（从游戏常识，标准对局中的值） |
| 2 | 玩家 2（从游戏常识，标准对局中的值） |
| 其他 | 其他对局中的玩家编号（如冒险模式多角色场景） |

具体值域由服务端分配规则决定，CARD_TAG.json 中无此 tag 记录（值不在 dbf 中静态定义）。
