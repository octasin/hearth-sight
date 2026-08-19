# MAX_SLOTS_PER_PLAYER_OVERRIDE (2017)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 3 call sites
> **🔵 客户端可验证**（GetTag 存在）
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

此 tag 覆盖每个玩家在战场上的随从槽位上限（推测默认值由游戏配置的 `MaxFriendlyMinionsPerPlayer` 决定，标准模式下为 7）。当此 tag 的值 > 0 时，游戏使用此值作为最大随从数替代默认值。

客户端在两个层级读取此 tag：

1. **玩家/英雄实体层级**：`GameState.GetMaxFriendlySlotsPerPlayer()` 首先检查当前玩家的英雄实体是否有此 tag。如果有且 > 0，直接返回该值。

2. **游戏实体层级**：如果玩家实体没有此 tag 或值为 0，则检查游戏实体（GameEntity）。如果游戏实体有此 tag 且 > 0，用它更新内部缓存的 `m_maxFriendlySlotsPerPlayer` 并返回。

3. **随从放置判定**：`ZonePlay.UpdateMaxSlotsPerPlayerFromGameState()` 在计算随从放置空间时也读取此 tag。如果游戏实体有此 tag 且 > 0，用该值覆盖默认槽位数；否则使用默认的 `m_MaxSlots`。

此 tag 无 dbf 记录，是纯运行时 tag——推测值由服务端根据游戏模式或卡牌效果在对局中设置。写入方未在客户端代码中。

## 代码引用

### GameState.cs — `GetMaxFriendlySlotsPerPlayer()`（行：869-885）
```csharp
		if (entity != null)
		{
			int tag = entity.GetTag(GAME_TAG.MAX_SLOTS_PER_PLAYER_OVERRIDE);
			if (tag > 0)
			{
				return tag;
			}
		}
		if (this.GetGameEntity() != null)
		{
			int tag2 = this.GetGameEntity().GetTag(GAME_TAG.MAX_SLOTS_PER_PLAYER_OVERRIDE);
			if (tag2 != this.m_maxFriendlySlotsPerPlayer && tag2 > 0)
			{
				this.m_maxFriendlySlotsPerPlayer = tag2;
			}
		}
		return this.m_maxFriendlySlotsPerPlayer;
```
两级查找：先查玩家英雄实体，再查游戏实体。值 > 0 时覆盖默认槽位数。

### ZonePlay.cs — `UpdateMaxSlotsPerPlayerFromGameState()`（行：648-657）
```csharp
		int num = (gameState.GetGameEntity() != null) ? gameState.GetGameEntity().GetTag(GAME_TAG.MAX_SLOTS_PER_PLAYER_OVERRIDE) : 0;
		if (num == 0)
		{
			num = this.m_MaxSlots;
		}
		int num2 = 0;
		if (this.DoesCardNeedSpaceOnBoard(InputManager.Get().GetHeldCard()))
		{
			num2 = 1;
		}
```
在计算随从放置空间时读取游戏实体的此 tag。为 0 则回退到默认槽位数 `m_MaxSlots`。

### GAME_TAG.cs — 枚举定义（行：343）
```csharp
	MAX_SLOTS_PER_PLAYER_OVERRIDE = 2017,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FAKE_ZONE | 2022 | 同系统——也是通过 tag 覆盖默认值的模式（覆盖实体所在区域） |
| FAKE_ZONE_POSITION | 2024 | 同系统——覆盖实体在区域中的位置 |

## 值语义

**类型**：数值（正整数）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无覆盖，使用默认槽位数（7） |
| > 0 (如 4、6、8) | 覆盖最大随从槽位数为指定值 |

值由客户端代码中的 `> 0` 判定逻辑确认：正值时使用 tag 值作为槽位数，0 或不存在时回退到默认值。具体的数值来源（如不同游戏模式预设的槽位数）客户端未暴露，推测由服务端设置。
