# BACON_DIABLO_FIGHT_DIABLO_PLAYER_ID (2226)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_DIABLO_FIGHT_DIABLO_PLAYER_ID 用于 Battlegrounds 迪亚波罗（Diablo）特殊战斗模式，存储扮演迪亚波罗的玩家 ID。

客户端有两个消费场景：
1. **GameState 监听**：当此 tag 发生变化时，触发 `OnDiabloFightPlayerIDChanged()` 回调——通知 GameState 迪亚波罗玩家已切换
2. **Leaderboard 视觉特效**：`PlayerLeaderboardCard.UpdateDiabloPlayerFightFX()` 读取此 tag，根据当前迪亚波罗玩家 ID 在计分板上显示特殊战斗特效——如果是当前实体是对应的迪亚波罗玩家，激活特效

写入方未在客户端代码中——推测此 tag 由服务端在迪亚波罗特殊战斗中设置。

## 代码引用

### GameState.cs — Tag 变更处理 (行: 1514)

```csharp
		if (tag == GAME_TAG.BACON_COMBAT_DAMAGE_CAP)
		{
			this.OnDamageCapChanged(change.oldValue, change.newValue);
			return;
		}
		if (tag != GAME_TAG.BACON_DIABLO_FIGHT_DIABLO_PLAYER_ID)
		{
			return;
		}
		this.OnDiabloFightPlayerIDChanged(change.oldValue, change.newValue);
		return;
```

在 `OnTagChanged` 处理中，当 BACON_DIABLO_FIGHT_DIABLO_PLAYER_ID 发生变化时调用 `OnDiabloFightPlayerIDChanged()`。

### PlayerLeaderboardCard.cs — 迪亚波罗战斗特效 (行: 193)

```csharp
public void UpdateDiabloPlayerFightFX(int oldValue = -1, int newValue = -1)
{
	if (newValue == -1)
	{
		newValue = GameState.Get().GetGameEntity().GetTag(GAME_TAG.BACON_DIABLO_FIGHT_DIABLO_PLAYER_ID);
	}
	if (oldValue == newValue)
	{
		return;
	}
	int friendlyPlayerId = GameState.Get().GetFriendlyPlayerId();
	bool flag = false;
	if (this.Entity.GetCurrentHealth() > 0)
	{
		if (friendlyPlayerId != newValue && newValue == this.Entity.GetTag(GAME_TAG.PLAYER_ID))
		{
			flag = true;
		}
```

读取游戏实体的 BACON_DIABLO_FIGHT_DIABLO_PLAYER_ID 来更新计分板卡的特效显示。如果当前实体就是迪亚波罗玩家（`PLAYER_ID == newValue` 且不是友方），激活特殊战斗 FX。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ID | 30 | 代码中与 BACON_DIABLO_FIGHT_DIABLO_PLAYER_ID 比较——判断当前实体是否为迪亚波罗玩家 |
| BACON_COMBAT_DAMAGE_CAP | 3291 | 同一 GameState.cs OnTagChanged 分支中处理——同属 Battlegrounds 特殊规则 tag |

## 值语义

**类型**：数值（int）——玩家 ID 引用

| 值 | 含义 |
|----|------|
| 0 或未设置 | 无迪亚波罗玩家 |
| 正整数 | 扮演迪亚波罗的玩家 ID——用于 GameState 事件通知和计分板特效 |

写入由服务端控制。推测在迪亚波罗特殊战斗开始时设置，战斗结束时清除。
