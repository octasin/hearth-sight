# BACON_COSTS_HEALTH_TO_BUY (2911)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 6 files, 9 call sites
> `_query_dbf_tag.py` → 3 records (CARD_TAG 3) | `_query_card_tag.py` → 3 cards
> 🔵 客户端可验证

## 机制

BACON_COSTS_HEALTH_TO_BUY 标记一张酒馆战棋随从的购买费用改用生命值支付（而非铸币）。拥有此 tag 的随从在购买时扣除生命值作为费用。

该 tag 的消费场景覆盖了酒馆战棋购买的完整视觉和逻辑流程：

**视觉层**：
- Actor 渲染时检查此 tag，有该 tag 的随从隐藏铸币图标（`m_baconCoinObject`），因为费用不是铸币。
- BigCard 大头卡中，对手的随从有此 tag 且处于购物阶段时，激活 `COST_HEALTH_TO_BUY` 法术特效（显示生命值扣减视觉效果）。
- TagVisualConfiguration 中，`SHOULD_USE_COST_HEALTH_TO_BUY` 条件检查：对手随从 + 有此 tag + 非战斗阶段 → 使用生命值费用显示。

**逻辑层**：
- GameState 移动随从时，如果被移动随从有此 tag，跳过法力水晶消耗提议（`ProposeManaCrystalUsage`）——因为费用是生命值而非法力。
- `PlayCustomMoveMinionTargetSpell` 中，有此 tag 的对手随从移动时，播放生命值扣减特效并显示扣减数值（`GetCost() * -1`）。
- `HasEnoughManaForMoveMinionHoverTarget` 中，有此 tag 的随从直接返回 true（不需要法力检查——费用是生命值）。
- 错误提示：`PlayErrors` 中，`REQ_ENOUGH_MANA` 错误被重定向——如果卡牌有 `CARD_ALTERNATE_COST.HEALTH` 或有此 tag，显示"生命值不足"而非"法力不足"。
- Card 的 tag 变更处理中，此 tag 变化触发 `UpdateMeshComponents`（刷新随从外观）。

该 tag 的值来自 dbf 卡牌静态配置（CARD_TAG 表），3 张卡牌拥有此 tag，值均为 1（布尔为真）。对局中不变化——仅为卡牌属性标记。

### 值的来源

dbf 静态配置（CARD_TAG 表）。3 张卡牌预设为 1，非运行时计算。

### 生命周期

对局开始时随卡牌定义加载。在整个购买流程中被多次读取（HasTag 检查）——从手牌渲染、费用验证、到购买动画。写入方未在客户端代码中，推测对局中值不变。

## 代码引用

### Actor.cs — `UpdateMeshComponents()` 中的硬币图标控制（行：4868-4877）

```csharp
if (this.m_baconCoinObject != null)
{
	bool flag5 = (this.m_entity != null && this.m_entity.HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY)) || (this.m_entityDef != null && this.m_entityDef.HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY));
	bool flag6 = this.m_entity != null && this.m_entity.HasTag(GAME_TAG.CARD_ALTERNATE_COST);
	bool flag7 = (this.m_entity != null && this.m_entity.IsBaconSpell()) || (this.m_entityDef != null && this.m_entityDef.IsBaconSpell());
	bool flag8 = (this.m_entity != null && this.m_entity.IsMinion()) || (this.m_entityDef != null && this.m_entityDef.IsMinion());
	GameState gameState = GameState.Get();
	GameEntity gameEntity = ((gameState != null) ? gameState.GetGameEntity() : null) ?? null;
	bool flag9 = gameEntity != null && !gameEntity.IsInBattlegroundsCombatPhase() && this.m_entity != null && this.m_entity.HasTag(GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST) && (this.m_entity.HasTag(GAME_TAG.BACON_OVERRIDE_BG_COST) || this.m_entity.HasTag(GAME_TAG.BACON_REDUCE_BUY_COST));
	this.m_baconCoinObject.SetActive(!flag5 && !flag6 && (flag7 || (flag9 && flag8 && this.m_entity != null && this.m_entity.GetControllerSide() == Player.Side.OPPOSING)));
}
```

消费代码：`flag5` 检查 entity 或 entityDef 是否有 BACON_COSTS_HEALTH_TO_BUY。如果 flag5 为 true，硬币图标被隐藏（`!flag5`）。同时检查 `CARD_ALTERNATE_COST`——两者都会隐藏硬币。

### BigCard.cs — 对手随从的大头卡生命值费用特效（行：1372-1376）

```csharp
bool flag = false;
if (cardActor.GetEntity() != null && cardActor.GetEntity().HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY) && !entity.IsControlledByFriendlySidePlayer() && ZoneMgr.Get().IsBattlegroundShoppingPhase())
{
	flag = true;
	bigCardActor.ActivateSpellBirthState(SpellType.COST_HEALTH_TO_BUY);
}
```

消费代码：三个条件同时满足时激活生命值费用特效：(1) 实体拥有此 tag，(2) 实体由对手控制，(3) 当前处于购物阶段。结果 flag 会影响后续硬币/费用显示逻辑。

### Card.cs — tag 变更触发外观刷新（行：3233-3247）

```csharp
if (tag <= GAME_TAG.BACON_COSTS_HEALTH_TO_BUY)
{
	if (tag != GAME_TAG.FORGE)
	{
		if (tag != GAME_TAG.BACON_COSTS_HEALTH_TO_BUY)
		{
			goto IL_A24;
		}
		if (this.m_actor != null)
		{
			this.m_actor.UpdateMeshComponents();
			goto IL_A24;
		}
		goto IL_A24;
	}
```

消费代码：在 Card 的 tag 变更处理 switch 中，BACON_COSTS_HEALTH_TO_BUY 变化时调用 `UpdateMeshComponents()` 刷新随从外观（因为费用显示图标需要更新）。

### GameState.cs — 移动随从时跳过法力水晶消耗（行：3881-3884）

```csharp
if (!movedEntity.HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY))
{
	ManaCrystalMgr.Get().ProposeManaCrystalUsage(card.GetEntity(), 0);
}
```

消费代码：在 `MoveMinionHoverTarget` 相关逻辑中，没有此 tag 的随从正常提议法力水晶消耗；有此 tag 的随从跳过此步骤——因为费用用生命值支付。

### GameState.cs — 自定义移动目标法术（行：3924-3932）

```csharp
if (movedEntity.HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY) && !movedEntity.IsControlledByFriendlySidePlayer())
{
	Spell spell = moveMinionTarget.GetHero().GetCard().GetActor().GetSpell(SpellType.COST_HEALTH_TO_BUY);
	if (spell != null)
	{
		spell.GetComponent<PlayMakerFSM>().FsmVariables.GetFsmString("DamageAmount").Value = Convert.ToString(moveMinionTarget.GetEntity().GetCost() * -1);
		spell.ActivateState(SpellStateType.BIRTH);
	}
}
```

消费代码：`PlayCustomMoveMinionTargetSpell`：对手随从有此 tag 时，激活生命值费用法术特效，并将 `DamageAmount` 设为随从费用的负值（即显示扣减生命值 = 购买费用）。

### GameState.cs — 跳过法力足够性检查（行：3971-3973）

```csharp
if (heldEntity.HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY))
{
	return true;
}
```

消费代码：`HasEnoughManaForMoveMinionHoverTarget`：有此 tag 的随从直接返回 true——不需要检查法力是否足够，因为费用是生命值而非法力。

### PlayErrors.cs — 错误提示重定向（行：416-419）

```csharp
TAG_CARD_ALTERNATE_COST tag = errorSource.GetTag<TAG_CARD_ALTERNATE_COST>(GAME_TAG.CARD_ALTERNATE_COST);
if (tag == TAG_CARD_ALTERNATE_COST.HEALTH || errorSource.HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY))
{
	return GameStrings.Get("GAMEPLAY_PlayErrors_REQ_ENOUGH_HEALTH");
}
```

消费代码：`REQ_ENOUGH_MANA` 错误处理中，如果卡牌的 alternate cost 是 HEALTH，或卡牌拥有 BACON_COSTS_HEALTH_TO_BUY tag，错误提示改为"生命值不足"（`REQ_ENOUGH_HEALTH`）而非"法力不足"。

### TagVisualConfiguration.cs — 视觉效果条件（行：637-644）

```csharp
case TagVisualActorCondition.SHOULD_USE_COST_HEALTH_TO_BUY:
	if (actor != null && actor.GetEntity() != null)
	{
		bool flag2 = !actor.GetEntity().IsControlledByFriendlySidePlayer();
		bool flag3 = actor.GetEntity().HasTag(GAME_TAG.BACON_COSTS_HEALTH_TO_BUY);
		bool flag4 = ZoneMgr.Get() != null && ZoneMgr.Get().IsBattlegroundBattlePhase();
		flag = (flag2 && !flag4 && flag3);
	}
	break;
```

消费代码：`SHOULD_USE_COST_HEALTH_TO_BUY` 视觉条件的三要素：(1) 对手控制，(2) 有此 tag，(3) 非战斗阶段（购物阶段才显示生命值费用）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARD_ALTERNATE_COST | 2837 | Actor.cs 中同条件隐藏硬币；PlayErrors 中 `CARD_ALTERNATE_COST.HEALTH` 与 BACON_COSTS_HEALTH_TO_BUY 并列触发生命值错误提示。CARD_ALTERNATE_COST 是通用替代费用系统（支持 HEALTH/ARMOR/CORPSES 等多种费用类型），BACON_COSTS_HEALTH_TO_BUY 是酒馆战棋专用的简化版（仅生命值），通过 dbf 布尔标记直接启用 |
| BACON_SHOW_OVERRIDEN_MINION_COST | 3973 | 同 Actor.cs 条件——与 BACON_COSTS_HEALTH_TO_BUY 并列影响费用显示（两者皆隐藏铸币图标但触发条件不同） |
| BACON_SELL_VALUE | 1587 | 同 GameState.cs `SetCustomMoveMinionTargetSpellVariables`——在同一方法中被读取，用于卖价显示。BACON_COSTS_HEALTH_TO_BUY 决定费用类型，BACON_SELL_VALUE 决定卖价 |

## 值语义

**类型**：布尔

| 值 | 含义 | 卡牌数 |
|----|------|--------|
| 1 | 购买费用改用生命值支付 | 3 |
| 0 / 无此 tag | 正常使用铸币购买 | 其余所有卡牌 |

## dbf

3 条记录，全部来自 CARD_TAG，值均为 1。卡牌预设此 tag 后，购买时生命值替代铸币。
