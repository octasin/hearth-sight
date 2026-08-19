# BACON_LOCKED_MULLIGAN_HERO (3877)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 4 files, 8 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> `_classify.py` → depth: standard
> 🔵 客户端可验证

## 机制

BACON_LOCKED_MULLIGAN_HERO 是酒馆战棋中标记英雄是否被"锁定"的布尔型 tag。在酒馆战棋的英雄选择阶段，玩家选择英雄后，该英雄可能被锁定。被锁定的英雄不能直接重选（reroll）——客户端根据此 tag 值控制重选按钮的可见性和行为类型。

客户端在 4 个文件中通过 HasTag 检查此 tag 的值来决定 UI 行为：

- **重选按钮可见性**：`ShouldShowHeroRerollButton()` 中，英雄未锁定时显示重选按钮；英雄被锁定但 `BACON_UNLOCK_MULLIGAN_HERO_ENABLED` 开启时也显示（此时按钮用作付费解锁入口而非免费重选）。结合 `ShouldEnableRerollButton()` 的返回值，从名称推断被锁定的英雄解锁是付费行为，可免费解锁时按钮类型为 FREE_UNLOCK，需付费时为 UNLOCK。
- **换牌 UI 控制**：`MulliganManager.ToggleHoldState()` 中，被锁定时禁用所有 hold 状态和换牌按钮，调用 `SendMulliganChooseOneTentativeSelect(0, false)`。参数 0 的语义为推断——从方法名 TentativeSelect（试探性选择）和锁定分支的禁用语义推断为"无选中/跳过选择"。
- **Tag 变更响应**：`Card.OnTagChanged()` 中，tag 值变化时清除重选按钮强制禁用状态、根据新值调用 `ConfigureLockedMulliganCardActor()` 配置锁定视觉表现、控制重选按钮显示（锁定时隐藏）。
- **Hero actor 加载**：`MulliganManager.OnHeroActorLoadAttempted()` 和 `TeammateHeroSelectViewer.CreateActorForMulligan()` 中，将锁定状态传给 `GameEntity.ConfigureLockedMulliganCardActor()` 配置视觉外观。该方法具体实现未在客户端代码中展开，推测控制锁定状态下的外观变化（如变色、图标叠加等），具体视觉效果为推断。

### 值的来源

写入方未在客户端代码中。dbf 无记录。从名称推断，值由服务端在对局中动态设置——推测在英雄选择阶段根据游戏规则决定哪些英雄处于锁定状态。

### 生命周期

客户端仅读取此 tag（全部为 HasTag 调用），未调用 SetTag。推测值在对局中可能变化——英雄初始可能锁定，通过付费或其他条件后可解锁。具体写入时机未在客户端暴露。

## 代码引用

### Entity.cs — `ShouldShowHeroRerollButton()`（行 3731-3741）

```csharp
public bool ShouldShowHeroRerollButton()
{
	global::Entity gameEntity = GameState.Get().GetGameEntity();
	if (gameEntity == null)
	{
		return false;
	}
	bool flag = !base.HasTag(GAME_TAG.BACON_LOCKED_MULLIGAN_HERO);
	bool flag2 = base.HasTag(GAME_TAG.BACON_LOCKED_MULLIGAN_HERO) && gameEntity.HasTag(GAME_TAG.BACON_UNLOCK_MULLIGAN_HERO_ENABLED);
	return flag || flag2;
}
```

两种情况下显示重选按钮：英雄未锁定（flag），或英雄被锁定但解锁功能已启用（flag2）。此方法仅控制可见性，按钮的具体行为由 `ShouldEnableRerollButton()` 决定。

### Entity.cs — `ShouldEnableRerollButton()`（行 3744-3783）

```csharp
public global::Entity.RerollButtonEnableResult ShouldEnableRerollButton(bool? hasFreeReroll = null, bool? hasPaidReroll = null)
{
	MulliganManager mulliganManager = MulliganManager.Get();
	if (mulliganManager != null)
	{
		bool flag = !mulliganManager.IsMulliganTimerLeftExceedBaconRerollButtonCutoff();
	}
	if (mulliganManager == null)
	{
		return global::Entity.RerollButtonEnableResult.MULLIGAN_NOT_ACTIVE;
	}
	if (mulliganManager.IsMulliganTimerLeftExceedBaconRerollButtonCutoff())
	{
		return global::Entity.RerollButtonEnableResult.INSUFFICIENT_MULLIGAN_TIME_LEFT;
	}
	if (this.BaconNumRerollLeft() <= 0)
	{
		return global::Entity.RerollButtonEnableResult.HERO_REROLL_LIMITATION_REACHED;
	}
	if ((hasFreeReroll != null && hasFreeReroll.Value) || this.BaconFreeRerollLeft() > 0)
	{
		if (!base.HasTag(GAME_TAG.BACON_LOCKED_MULLIGAN_HERO))
		{
			return global::Entity.RerollButtonEnableResult.FREE;
		}
		return global::Entity.RerollButtonEnableResult.FREE_UNLOCK;
	}
	else
	{
		if ((hasPaidReroll == null || !hasPaidReroll.Value) && NetCache.Get().GetBattlegroundsTokenBalance() <= 0L)
		{
			return global::Entity.RerollButtonEnableResult.OUT_OF_CURRENCY;
		}
		if (!base.HasTag(GAME_TAG.BACON_LOCKED_MULLIGAN_HERO))
		{
			return global::Entity.RerollButtonEnableResult.REROLL;
		}
		return global::Entity.RerollButtonEnableResult.UNLOCK;
	}
}
```

四条分支均由锁定状态（HasTag）区分返回值：

| 前置条件 | 未锁定 | 已锁定 |
|---------|--------|--------|
| 有免费重选次数 | FREE | FREE_UNLOCK |
| 有付费重选余额 | REROLL | UNLOCK |
| 无余额 | OUT_OF_CURRENCY（不做区别） | |

### Card.cs — `OnTagChanged()`（行 3334-3360）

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
	else
	{
		if (!(this.m_actor != null))
		{
			goto IL_A24;
		}
		PlayerLeaderboardMainCardActor component3 = this.m_actor.GetComponent<PlayerLeaderboardMainCardActor>();
		GameEntity gameEntity = GameState.Get().GetGameEntity();
		if (component3 != null && gameEntity != null)
		{
			component3.ClearRerollButtonForcedDisabledState();
			gameEntity.ConfigureLockedMulliganCardActor(component3, change.newValue != 0);
			component3.SetShowHeroRerollButton(change.newValue == 0, null);
			goto IL_A24;
		}
		goto IL_A24;
	}
}
```

tag 值变化时：清除重选按钮强制禁用状态、调用 `ConfigureLockedMulliganCardActor()` 配置锁定视觉表现（`change.newValue != 0` 为 true 时表示锁定）、锁定时隐藏重选按钮（`SetShowHeroRerollButton` 参数为 `change.newValue == 0`，锁定时为 false）。`ConfigureLockedMulliganCardActor()` 内部实现未在客户端代码中展开，推测控制英雄卡牌锁定状态下的外观变化。

### MulliganManager.cs — `ToggleHoldState()`（行 2874-2897）

```csharp
public void ToggleHoldState(global::Card toggleCard)
{
	global::Entity entity = (toggleCard != null) ? toggleCard.GetEntity() : null;
	if (entity != null && entity.HasTag(GAME_TAG.BACON_LOCKED_MULLIGAN_HERO))
	{
		int num = 0;
		while (this.m_startingCards != null && num < this.m_startingCards.Count)
		{
			this.ToggleHoldState(num, true, false);
			num++;
		}
		if (this.mulliganButtonWidget != null)
		{
			this.mulliganButtonWidget.SetEnabled(false);
			this.mulliganButtonWidget.gameObject.SetActive(false);
		}
		Network.Get().SendMulliganChooseOneTentativeSelect(0, false);
		if (this.conditionalHelperTextLabel != null)
		{
			this.conditionalHelperTextLabel.gameObject.SetActive(true);
		}
		this.ShowSeasonPassPurchaseFTUEIfNeeded();
		return;
	}
	// ... 正常换牌逻辑（未被锁定）
```

被锁定时：所有起始手牌设为 hold 状态、隐藏换牌按钮、调用 `SendMulliganChooseOneTentativeSelect(0, false)`（参数 0 语义为推断——从方法名和锁定分支的禁用语义推断为"无选中/跳过选择"）、显示条件提示文本、触发赛季通行证购买引导。`ShowSeasonPassPurchaseFTUEIfNeeded()` 不直接检查此 tag 值，仅因流程进入锁定分支才被调用。

### MulliganManager.cs — `OnHeroActorLoadAttempted()`（行 5214-5235）

```csharp
global::Card card = (global::Card)callbackData;
global::Entity entity = card.GetEntity();
if (entity != null)
{
	GameState.Get().GetGameEntity().ConfigureLockedMulliganCardActor(component, entity.HasTag(GAME_TAG.BACON_LOCKED_MULLIGAN_HERO));
}
component.SetCard(card);
component.SetCardDefFromCard(card);
component.SetPremium(card.GetPremium());
component.UpdateAllComponents(true);
if (card.GetActor() != null)
{
	card.GetActor().Destroy();
}
card.SetActor(component);
component.SetEntity(card.GetEntity());
component.UpdateAllComponents(true);
component.SetUnlit();
LayerUtils.SetLayer(component.gameObject, base.gameObject.layer, null);
component.GetMeshRenderer(false).gameObject.layer = 8;
component.GetHealthObject().Hide();
GameState.Get().GetGameEntity().ApplyMulliganActorStateChanges(component);
```

英雄 actor 加载完成后，将锁定状态传给 `ConfigureLockedMulliganCardActor()`。推测该方法根据传入的 bool 值配置 actor 的锁定视觉表现——其内部实现未在客户端代码中展开，具体视觉效果为推断。

### TeammateHeroSelectViewer.cs — `CreateActorForMulligan()`（行 104-123）

```csharp
private void CreateActorForMulligan(TeammateEntityData entityData, Actor entityActor, DefLoader.DisposableFullDef cardDef)
{
	global::Entity entity = new global::Entity();
	entity.InitCard();
	entity.LoadCard(cardDef.EntityDef.GetCardId(), null, false);
	base.SetTagsForTeammateEntity(entity, entityData, cardDef.EntityDef.GetTags(), TAG_ZONE.HAND);
	entityActor.SetEntity(entity);
	entityActor.SetCard(entity.GetCard());
	entity.GetCard().SetActor(entityActor);
	base.SetActorStatsAndDefinitions(cardDef, entityData, entityActor);
	entityActor.SetUnlit();
	entityActor.GetMeshRenderer(false).gameObject.layer = 8;
	entityActor.GetHealthObject().Hide();
	GameState.Get().GetGameEntity().ConfigureLockedMulliganCardActor(entityActor, entity.HasTag(GAME_TAG.BACON_LOCKED_MULLIGAN_HERO));
	GameState.Get().GetGameEntity().ApplyMulliganActorStateChanges(entityActor);
	entityActor.transform.localScale = GameState.Get().GetGameEntity().GetAlternateMulliganActorScale();
	entityActor.UpdateAllComponents(true);
	entityActor.GetCard().SetAlwaysShowCardsInTooltip(true);
	entityActor.GetCard().CreateCardsInTooltip();
}
```

队友英雄选择界面中创建 mulligan actor 时，同样将锁定状态传给 `ConfigureLockedMulliganCardActor()` 配置视觉外观。

### GAME_TAG.cs — 枚举定义（行 1859）

```csharp
BACON_LOCKED_MULLIGAN_HERO = 3877,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_UNLOCK_MULLIGAN_HERO_ENABLED | 3896 | 同条件中——`ShouldShowHeroRerollButton()` 中，解锁功能开启时被锁定英雄仍可显示重选按钮（用作付费解锁入口） |
| BACON_NUM_MULLIGAN_REFRESH_USED | 3842 | 功能相关——同为战棋重选系统的 tag，一个控制锁定状态，一个记录已使用重选次数。代码上两者在 `OnTagChanged` 的同一 if-else 链中相邻 |
| BACON_SHOW_OVERRIDEN_MINION_COST | 3973 | `OnTagChanged` 分支中相邻——位于同一 if-else 链中，但未经功能验证，从代码结构推测可能仅是代码组织上的巧合 |

## 值语义

**类型**：布尔（非零即锁定）

代码中通过 `change.newValue != 0` 判断锁定状态，即非零值均视为锁定。所有客户端 HasTag 调用仅区分零/非零，未对具体非零值做差异化处理。客户端无 SetTag 调用，未观察到值 2、3 等非标准值的消费逻辑，但无法排除服务端使用非 1 值表达不同锁定状态的可能性。

| 值 | 含义 |
|----|------|
| 0 | 英雄未锁定——可正常使用重选 |
| 非零 (≥1) | 英雄已锁定——重选按钮隐藏或替换为付费解锁按钮（取决于 `BACON_UNLOCK_MULLIGAN_HERO_ENABLED` 和重选次数/余额） |

## dbf

无记录。值为运行时由服务端动态设置。
