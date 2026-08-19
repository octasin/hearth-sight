# BACON_SHOW_OVERRIDEN_MINION_COST (3973)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

控制酒馆战棋中对手随从费用的覆盖显示行为。此 tag 本身不改变费用数值（由 `BACON_OVERRIDE_BG_COST` (2437) 或 `BACON_REDUCE_BUY_COST` (2438) 控制），而是在两处决定 UI 如何展示费用变更：

- **费用隐藏决策**（`Actor.ShouldHideCost()`）：在酒馆战棋购物阶段，对手方随从如果同时拥有此 tag 和 `BACON_OVERRIDE_BG_COST` / `BACON_REDUCE_BUY_COST`，`flag2` 为 true。对于非酒馆法术随从，`!flag2` 为 false 导致"技术等级法力宝石"隐藏路径被跳过——此随从的费用显示不由常规路径控制，推测交由费用覆盖的专用显示逻辑接管。
- **Bacon 硬币图标**（`Actor.UpdateEliteComponent()`）：在非战斗阶段，对手方随从如果同时拥有此 tag 和费用覆盖 tag（且不涉及 `BACON_COSTS_HEALTH_TO_BUY` 或 `CARD_ALTERNATE_COST` 的互斥条件），激活 bacon 硬币对象（`m_baconCoinObject.SetActive(true)`），推测用于视觉上指示费用覆盖状态。
- **Tag 变化响应**（`Card.OnTagChanged()`）：此 tag 值变更时触发 Actor 的 `UpdateMeshComponents()`、`UpdateTextComponents()`、`UpdateHighlights()`，即时刷新整个 Actor 显示状态。此处理路径（IL_4F7）同时被 `BACON_OVERRIDE_BG_COST` 和 `BACON_REDUCE_BUY_COST` 共享——三个 tag 变更触发同一组 UI 刷新。

综上，客户端代码中此 tag 仅用于 UI 显示控制，作为信号告知展示层"此随从有费用覆盖，请按覆盖样式渲染"。

值的来源：此 tag 在客户端代码中仅被读取（HasTag），且 dbf 中无记录。写入方未在客户端代码中，推测由服务端在酒馆战棋购物阶段根据费用覆盖效果动态设置。

### 生命周期

推测在酒馆战棋购物阶段由服务端动态设置。随从进入商店时可能被赋予此标记，推测在离开商店或费用覆盖失效时移除。对局中可变。

## 代码引用

### Actor.cs — `ShouldHideCost()`（行：3570）

```csharp
private bool ShouldHideCost(Entity entity)
{
	bool flag = GameMgr.Get().IsBattlegrounds();
	GameEntity gameEntity = (GameState.Get() == null) ? null : GameState.Get().GetGameEntity();
	bool flag2 = flag && entity.IsMinion() && gameEntity != null && 
		gameEntity.IsInBattlegroundsShopPhase() && 
		entity.HasTag(GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST) && 
		entity.GetControllerSide() != Player.Side.FRIENDLY && 
		(entity.HasTag(GAME_TAG.BACON_OVERRIDE_BG_COST) || entity.HasTag(GAME_TAG.BACON_REDUCE_BUY_COST));
	bool flag3 = entity.GetTag(GAME_TAG.CARD_ALTERNATE_COST) == 5 && entity.GetZone() != TAG_ZONE.HAND;
	return this.HasHideStats(this.m_entity) || this.m_entity.HasTag(GAME_TAG.HIDE_COST) || 
		this.m_showCostOverride == -1 || (this.m_showCostOverride != 1 && !flag3 && 
		((!entity.IsBaconSpell() && !flag2 && this.UseTechLevelManaGem(false)) || 
		(entity.IsBaconSpell() && entity.GetControllerSide() == Player.Side.FRIENDLY)));
}
```

`flag2` 在对手方随从拥有此 tag 且处于 BG 购物阶段时被设为 true。对于非酒馆法术随从，`!flag2` 为 false 导致"技术等级法力宝石"隐藏路径被跳过——此随从的费用显示不由常规路径控制，推测进入费用覆盖的专用显示逻辑。

### Actor.cs — `UpdateEliteComponent()`（行：4876）

```csharp
if (this.m_baconCoinObject != null)
{
	bool flag5 = (this.m_entity != null && this.m_entity.HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY)) || 
		(this.m_entityDef != null && this.m_entityDef.HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY));
	bool flag6 = this.m_entity != null && this.m_entity.HasTag(GAME_TAG.CARD_ALTERNATE_COST);
	bool flag7 = (this.m_entity != null && this.m_entity.IsBaconSpell()) || 
		(this.m_entityDef != null && this.m_entityDef.IsBaconSpell());
	bool flag8 = (this.m_entity != null && this.m_entity.IsMinion()) || 
		(this.m_entityDef != null && this.m_entityDef.IsMinion());
	GameState gameState = GameState.Get();
	GameEntity gameEntity = ((gameState != null) ? gameState.GetGameEntity() : null) ?? null;
	bool flag9 = gameEntity != null && !gameEntity.IsInBattlegroundsCombatPhase() && 
		this.m_entity != null && this.m_entity.HasTag(GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST) && 
		(this.m_entity.HasTag(GAME_TAG.BACON_OVERRIDE_BG_COST) || this.m_entity.HasTag(GAME_TAG.BACON_REDUCE_BUY_COST));
	this.m_baconCoinObject.SetActive(!flag5 && !flag6 && 
		(flag7 || (flag9 && flag8 && this.m_entity != null && this.m_entity.GetControllerSide() == Player.Side.OPPOSING)));
}
```

`flag9` 决定是否激活 bacon 硬币对象——在非战斗阶段，对手方随从同时拥有此 tag 和费用覆盖 tag 时设为 true。最终 `m_baconCoinObject.SetActive()` 依赖于 `flag9`、`flag8`（是随从）和对手方控制，并与 `flag5`（生命值购买）和 `flag6`（替代费用）互斥。

### Card.cs — `OnTagChanged()` 范围路由（行：3229）

```csharp
else if (tag <= GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST)
{
	if (tag <= GAME_TAG.BACON_IS_POTENTIAL_TRINKET)
	{
		// ... FORGE, BACON_COSTS_HEALTH_TO_BUY 等 tag 的分支处理 ...
	}
```

`tag <= GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST` 在反编译的 `OnTagChanged()` 分支链中将执行流路由到包含此 tag 处理逻辑的代码块。

### Card.cs — `OnTagChanged()` 精确路由（行：3338）

```csharp
else if (tag != GAME_TAG.BACON_NUM_MULLIGAN_REFRESH_USED)
{
	if (tag != GAME_TAG.BACON_LOCKED_MULLIGAN_HERO)
	{
		if (tag != GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST)
		{
			goto IL_A24;
		}
		goto IL_4F7;
	}
```

当 `tag` 正是 `BACON_SHOW_OVERRIDEN_MINION_COST` 时，`tag != GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST` 为 false，跳过 `goto IL_A24`，执行 `goto IL_4F7` 跳转到共享处理逻辑。

### Card.cs — `IL_4F7` 处理（行：3528）

```csharp
IL_4F7:
if (this.m_actor != null)
{
	this.m_actor.UpdateMeshComponents();
	this.m_actor.UpdateTextComponents();
	this.m_actor.UpdateHighlights();
	goto IL_A24;
}
goto IL_A24;
```

当此 tag 值变更时（以及 `BACON_OVERRIDE_BG_COST`、`BACON_REDUCE_BUY_COST` 变更时——三者共享 IL_4F7），如果 Actor 存在，触发网格、文本和高亮组件的全量刷新，确保费用显示即时反映当前 tag 状态。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_OVERRIDE_BG_COST | 2437 | 前置条件——随从费用被覆盖，与此 tag 共享 IL_4F7 OnTagChanged 处理 |
| BACON_REDUCE_BUY_COST | 2438 | 前置条件——购买费用被减免，与此 tag 共享 IL_4F7 OnTagChanged 处理 |
| HIDE_COST | 684 | 在 `ShouldHideCost()` 中并列检查的另一条隐藏路径，不由 BG 阶段条件限制 |

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 存在（HasTag = true） | 信号：此随从有费用覆盖，按覆盖样式渲染费用 UI |
| 不存在（HasTag = false） | 使用默认费用显示 |

值由服务端动态设置（客户端代码中未找到写入点），仅对对手方随从生效，且仅在酒馆战棋非战斗/购物阶段通过 UI 检查生效。
