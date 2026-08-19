# BACON_NUM_MAX_REROLL_PER_HERO (3848)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_NUM_MAX_REROLL_PER_HERO 是酒馆战棋中设置在每个玩家英雄上的最大重选（reroll）次数的数值型 tag。它存储于 GameEntity 上，作为全局上限——所有玩家的重选次数不能超过此值。

与 BACON_NUM_MULLIGAN_REFRESH_USED (3842) 配对使用，计算公式为 `MAX - USED = 剩余次数`。客户端在三个位置读取此值：
1. Entity.BaconNumRerollLeft() — 计算剩余重选次数
2. PlayerLeaderboardMainCardActor — 显示 "used/max" 格式文本
3. Card OnTagChanged — 当已使用次数变化时，对比最大次数判断是否还有剩余

### 值的来源

推测由服务端在对局创建时根据规则设置（可能随回合/酒馆等级变化）。dbf 无记录——值为运行时配置。

### 生命周期

客户端仅读取。推测值可能在特定条件下变化（如进入新回合增加上限）。

## 代码引用

### Entity.cs — `BaconNumRerollLeft()`（行 3786-3794）

```csharp
public int BaconNumRerollLeft()
{
	global::Entity gameEntity = GameState.Get().GetGameEntity();
	if (gameEntity == null)
	{
		return 0;
	}
	return gameEntity.GetTag(GAME_TAG.BACON_NUM_MAX_REROLL_PER_HERO) - base.GetTag(GAME_TAG.BACON_NUM_MULLIGAN_REFRESH_USED);
}
```

从 GameEntity 读取最大重选次数，减去自身已使用次数。

### PlayerLeaderboardMainCardActor.cs — 重选按钮文本（行 103-105）

```csharp
int num = (this.m_entity == null) ? 0 : this.m_entity.GetTag(GAME_TAG.BACON_NUM_MULLIGAN_REFRESH_USED);
int tag = gameEntity.GetTag(GAME_TAG.BACON_NUM_MAX_REROLL_PER_HERO);
this.m_heroRerollButton.SetText(string.Format("{0}/{1}", num, tag));
```

与已使用次数配对显示在重选按钮上。

### Card.cs — OnTagChanged 判断剩余（行 3368-3374）

```csharp
PlayerLeaderboardMainCardActor component4 = this.m_actor.GetComponent<PlayerLeaderboardMainCardActor>();
global::Entity gameEntity2 = GameState.Get().GetGameEntity();
if (component4 != null && gameEntity2 != null)
{
	bool flag = NetCache.Get().GetBattlegroundsTokenBalance() > 0L;
	component4.ClearRerollButtonForcedDisabledState();
	component4.SetShowHeroRerollButton(true, new bool?(flag && change.newValue < gameEntity2.GetTag(GAME_TAG.BACON_NUM_MAX_REROLL_PER_HERO)));
}
```

当已使用次数变化时，检查新值是否小于最大次数来决定是否显示重选按钮。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_NUM_MULLIGAN_REFRESH_USED | 3842 | 配对使用——MAX - USED = 剩余次数 |

## 值语义

**类型**：数值（上限）

| 值 | 含义 |
|----|------|
| 0 | 无重选可用 |
| >0 | 每英雄可使用的最大重选次数 |

## dbf

无记录。值为运行时由服务端配置。
