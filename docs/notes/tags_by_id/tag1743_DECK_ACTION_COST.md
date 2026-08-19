# DECK_ACTION_COST (1743)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 7 call sites
> `_query_dbf_tag.py` → 94 records (CARD_TAG) | `_query_card_tag.py` → 94 cards

## 机制

DECK_ACTION_COST 表示"牌库动作"的法力值消耗——即从牌库中直接使用卡牌能力所需的费用。这类能力包括：

- **可交易（Tradeable）**：支付 1 点法力，将卡牌洗入牌库并抽一张牌
- **可锻造（Forgeable）**：支付 2 点法力，将卡牌升级为锻造版本
- **可准备（Prepareable / Quickdraw）**：在特定条件下从牌库使用卡牌

核心消费逻辑在 `Card.UpdateDeckActionHover()` 中：当玩家鼠标悬停在牌库中具有 DECK_ACTION_COST 的卡牌上时，检查其是否有可交易/可锻造/可准备能力，展示对应的悬浮提示。

费用验证在 `Card.HasEnoughManaToDeckAction()` 中：将 DECK_ACTION_COST 与玩家当前可用资源比较，判断是否有足够法力执行牌库动作。

在 `Entity` 的 tag 变更处理中，DECK_ACTION_COST 被实时监控——当该 tag 在 tag 变更消息中出现时，调用 `SetRealTimeDeckActionCost()` 更新运行时的费用值。这表明 DECK_ACTION_COST 可能在游戏过程中被动态修改（如减费效果）。

dbf 中有 94 张卡牌配置了此 tag，值分布为 1（72 张）和 2（22 张）。从分布规律和游戏系统推断：值 1 对应可交易（Tradeable），值 2 对应可锻造（Forge）——但此映射是基于数据分布和游戏常识的推断，代码中 DECK_ACTION_COST 的值并未直接用于区分动作类型。值在 dbf 中静态配置，但运行时可能被效果修改。

## 代码引用

### Card.cs — `UpdateDeckActionHover()`（行：5252-5266）

```csharp
public void UpdateDeckActionHover(bool show = true)
{
	if (show)
	{
		int num = this.m_entity.GetTag(GAME_TAG.DECK_ACTION_COST);
		if (this.m_entity.IsTradeable())
		{
			this.ShowTradeableHover();
		}
		else if (this.m_entity.IsForgeable())
		{
			this.ShowForgeableHover();
		}
		else if (this.m_entity.IsPrepareable())
```

牌库悬浮提示入口——读取 DECK_ACTION_COST 后检查卡牌拥有的牌库动作类型（可交易 → 可锻造 → 可准备），展示对应的悬浮提示 UI。

### Card.cs — `HasEnoughManaToDeckAction()`（行：10561-10569）

```csharp
public bool HasEnoughManaToDeckAction()
{
	if (this.m_entity == null || this.m_entity.GetController() == null)
	{
		return false;
	}
	int num = Math.Max(this.m_entity.GetTag(GAME_TAG.DECK_ACTION_COST), 0);
	int numAvailableResources = this.m_entity.GetController().GetNumAvailableResources();
	return num <= numAvailableResources;
}
```

费用验证——将 DECK_ACTION_COST（取最大值 0 防止负值）与玩家当前可用法力比较，判断是否可执行牌库动作。

### Card.cs — tag 变更处理（行：3183-3194）

```csharp
else if (tag <= GAME_TAG.DECK_ACTION_COST)
{
	if (tag - GAME_TAG.FAKE_ZONE <= 1)
	{
		this.SetPredictedZonePosition(0);
		goto IL_A24;
	}
	if (tag != GAME_TAG.DECK_ACTION_COST)
	{
		goto IL_A24;
	}
	this.DoOptionHighlight(GameState.Get());
	goto IL_A24;
}
```

在 tag 变更的大 switch 中，DECK_ACTION_COST 作为比较边界出现。当变更的 tag 恰好是 DECK_ACTION_COST 自身时，触发 `DoOptionHighlight`——刷新卡牌可交互高亮状态（费用变化可能改变可执行性）。

### Entity.cs — tag 变更处理（行：324-333）

```csharp
else if (tag <= GAME_TAG.DECK_ACTION_COST)
{
	if (tag != GAME_TAG.BACON_MUKLA_BANANA_SPAWN_COUNT)
	{
		if (tag != GAME_TAG.DECK_ACTION_COST)
		{
			return;
		}
		this.SetRealTimeDeckActionCost(change.Value);
		return;
	}
```

在 Entity 层的 tag 变更处理中，DECK_ACTION_COST 变更时调用 `SetRealTimeDeckActionCost` 更新实时的费用值。用于响应服务端下发的费用变更（如减费光环）。

### Entity.cs — tag 变更处理（另一处）（行：2944-2948）

```csharp
if (name == GAME_TAG.DECK_ACTION_COST)
{
	this.SetRealTimeDeckActionCost(tag.Value);
	continue;
}
```

另一处 tag 变更处理——相同的实时费用更新逻辑，在遍历 tag 变更列表时响应 DECK_ACTION_COST 的变化。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TRADEABLE | 1720 | 牌库动作的一种——支付 1 费交易 |
| FORGE | 2785 | 牌库动作的一种——支付 2 费锻造 |
| PREPARE | 4354 | 牌库动作的一种——Quickdraw 机制 |

## 值语义

**类型**：数值（法力值消耗）

| 值 | 卡牌数 | 含义 |
|----|--------|------|
| 1 | 72 | 1 点法力值消耗（对应 Tradeable） |
| 2 | 22 | 2 点法力值消耗（对应 Forgeable） |

94 条记录均来自 CARD_TAG.json（dbf 静态配置）。运行时值可能被效果（如减费）动态修改——Entity 层的 `SetRealTimeDeckActionCost` 响应服务端 tag 变更消息更新值。
