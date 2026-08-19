# BACON_COMBAT_DAMAGE_CAP (2089)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 4 files, 4 call sites
> **🔵 客户端可验证**（GetTag 存在）
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

此 tag 存储酒馆战棋（Battlegrounds）对局的伤害上限值。在酒馆战棋中，玩家受到的单次战斗伤害不会超过此上限（用对手酒馆等级计算的额外伤害在此上限之上仍可能超过，但基础伤害被钳制）。

客户端在四个位置消费此 tag：

1. **伤害上限变化响应**（`GameState`）：在 tag 变更处理中，当 `BACON_COMBAT_DAMAGE_CAP` 变化时触发 `OnDamageCapChanged()`，驱动 UI 通知和特效更新。

2. **排行榜显示**（`PlayerLeaderboardManager`）：当排行榜面板更新伤害上限显示时，如果传入值为 -1（表示"使用当前值"），回退读取游戏实体的此 tag 作为实际值。用于同步排行榜 UI 和实际游戏状态。

3. **近期战斗面板**（`PlayerLeaderboardRecentCombatsPanel`）：在显示近期战斗记录的面板中，直接从游戏实体读取此 tag 的值来展示当前的伤害上限，并在面板上显示对应的数值文本。

4. **击杀语音判定**（`TB_BaconShop`）：在判断是否需要播放致命击杀语音时，读取此 tag 作为伤害上限。如果对手的总伤害（科技等级 + 随从合计等级）超过此上限且上限有效，则将伤害钳制到此上限值再判断是否致命。

此 tag 无 dbf 记录，是纯运行时 tag。写入方未在客户端代码中——推测由服务端根据对局进程（如剩余玩家数）动态更新伤害上限值（例如：剩余 4 人时取消上限变为 -1）。

## 代码引用

### GameState.cs — tag 变更处理（行：1507-1517）
```csharp
		else if (tag != GAME_TAG.CURRENT_PLAYER)
		{
			if (tag == GAME_TAG.BACON_COMBAT_DAMAGE_CAP)
			{
				this.OnDamageCapChanged(change.oldValue, change.newValue);
				return;
			}
			if (tag != GAME_TAG.BACON_DIABLO_FIGHT_DIABLO_PLAYER_ID)
			{
				return;
			}
```
当 tag 值变化（如伤害上限从 15 变为可致死或取消上限）时，触发 UI 响应。

### PlayerLeaderboardManager.cs — 排行榜伤害上限（行：635-642）
```csharp
		if (newValue == -1)
		{
			newValue = GameState.Get().GetGameEntity().GetTag(GAME_TAG.BACON_COMBAT_DAMAGE_CAP);
		}
		if (!forceUpdate && oldValue == newValue && this.m_wasLeaderboardDamageCapFXActive == enabled)
		{
			yield return null;
		}
```
-1 表示"使用游戏实体的当前值"，回退读取实际伤害上限。

### PlayerLeaderboardRecentCombatsPanel.cs — 面板显示（行：96-103）
```csharp
	private void UpdateDamageCap()
	{
		if (this.m_damageCap != null)
		{
			this.m_damageCapValue = GameState.Get().GetGameEntity().GetTag(GAME_TAG.BACON_COMBAT_DAMAGE_CAP);
			this.m_damageCap.gameObject.SetActive(GameState.Get().GetGameEntity().GetRealtimeBaconDamageCapEnabled());
			this.m_damageCap.SetText(this.m_damageCapValue.ToString());
		}
	}
```
直接读取此 tag 的值，在近期战斗面板上显示当前伤害上限数值。

### TB_BaconShop.cs — 击杀 VO 判定（行：1669-1676）
```csharp
		int num = player.GetTag(GAME_TAG.PLAYER_TECH_LEVEL) + this.GetPlayerCombinedMinionsTechLevel(player);
		int tag = GameState.Get().GetGameEntity().GetTag(GAME_TAG.BACON_COMBAT_DAMAGE_CAP);
		if (tag != 0 && num > tag && GameState.Get().GetGameEntity().GetRealtimeBaconDamageCapEnabled())
		{
			num = tag;
		}
		if (num >= defense)
```
将对手总伤害钳制到伤害上限后再判断是否致命。

### GAME_TAG.cs — 枚举定义（行：69）
```csharp
	BACON_COMBAT_DAMAGE_CAP = 2089,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_COMBAT_DAMAGE_CAP_ENABLED | 3403 | 前置条件——`GetRealtimeBaconDamageCapEnabled()` 返回 true 时伤害上限才生效 |
| PLAYER_TECH_LEVEL | 1370 | 配合使用——计算总伤害时加上玩家的科技等级 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 正整数（推测常见值为 15） | 当前伤害上限值（前四名后可能变化或取消） |
| -1 | 无伤害上限（取消上限限制） |
| 0 | 上限未启用或无效 |

代码中的 `tag != 0`、`newValue == -1`、`num > tag` 等判定逻辑表明：0 表示上限未生效，-1 表示无限伤害（无上限），正值表示当前上限的具体数值。具体值由服务端根据对局进程控制。
