# BACON_NUM_MULLIGAN_REFRESH_USED (3842)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_NUM_MULLIGAN_REFRESH_USED 是酒馆战棋中记录玩家已使用的英雄重选（mulligan refresh）次数的数值型 tag。客户端在三个位置读取此值来计算和显示剩余重选次数。

核心计算在 Entity.BaconNumRerollLeft() 中：`MAX_REROLL_PER_HERO - MULLIGAN_REFRESH_USED`，即最大重选次数减去已使用次数 = 剩余次数。这是一个简单的减法计数关系。

在 PlayerLeaderboardMainCardActor 中，已使用次数和最大次数以 "used/max" 格式显示在重选按钮上（如 "2/5"）。在 Card 的 OnTagChanged 中，此 tag 的变化会触发重选按钮状态更新（根据新值判断是否还有剩余次数和是否有 token 余额）。

### 值的来源

推测由服务端在玩家使用重选功能后递增。dbf 无记录——值为运行时动态计数。

### 生命周期

客户端仅读取。推测值在对局中递增（每次重选 +1），不递减（不像倒计时）。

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

核心计算逻辑：从 GameEntity 读取最大次数（3848），减去自身已使用次数（3842）= 剩余次数。

### PlayerLeaderboardMainCardActor.cs — 重选按钮文本（行 103-105）

```csharp
int num = (this.m_entity == null) ? 0 : this.m_entity.GetTag(GAME_TAG.BACON_NUM_MULLIGAN_REFRESH_USED);
int tag = gameEntity.GetTag(GAME_TAG.BACON_NUM_MAX_REROLL_PER_HERO);
this.m_heroRerollButton.SetText(string.Format("{0}/{1}", num, tag));
```

在排行榜卡牌 actor 中显示 "已用/最大" 格式的重选次数。

### Card.cs — OnTagChanged 重选按钮更新（行 3334-3374）

```csharp
else if (tag != GAME_TAG.BACON_NUM_MULLIGAN_REFRESH_USED)
{
	// ... other tag handling ...
}
// Handler for when BACON_NUM_MULLIGAN_REFRESH_USED changes:
component4.SetShowHeroRerollButton(true, new bool?(flag && change.newValue < gameEntity2.GetTag(GAME_TAG.BACON_NUM_MAX_REROLL_PER_HERO)));
```

在 OnTagChanged 中，当已使用次数变化且新值小于最大次数时，显示重选按钮。flag 检查 token 余额。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_NUM_MAX_REROLL_PER_HERO | 3848 | 配对使用——MAX - USED = 剩余次数 |

## 值语义

**类型**：数值（计数器）

| 值 | 含义 |
|----|------|
| 0 | 未使用重选 |
| >0 | 已使用的重选次数 |

## dbf

无记录。值为运行时动态计数。
