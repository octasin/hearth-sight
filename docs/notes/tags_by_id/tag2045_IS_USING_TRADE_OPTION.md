# IS_USING_TRADE_OPTION (2045)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 5 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

IS_USING_TRADE_OPTION 标记实体正在使用可交易（Tradeable）机制 -- 即玩家选择将卡牌交易回牌库而非正常打出。当此 tag 为 true 时，客户端的动画和特效系统会走交易专用路径而非默认打出路径。

具体效果：
- 手牌到牌库过渡时，触发交易特效（而非默认的退库动画）
- 交易成功后，在历史记录中创建假隐藏实体（fake hidden entity）以正确展示交易历史
- 法术特效控制器跳过默认打出特效 -- 交易动作不需要正常的 spell play 动画

写入方未在客户端代码中 -- 推测此 tag 由服务端在玩家选择交易选项时写入，交易完成后清除。

## 代码引用

### Card.cs -- `Check_HandToDeck()` (行: 7407)

```csharp
	private bool Check_HandToDeck(Actor oldActor, ref bool transitionHandled)
	{
		if (this.m_prevZone is ZoneHand && this.m_zone is ZoneDeck && GameState.Get().IsPastBeginPhase())
		{
			if (!this.m_suppressHandToDeckTransition)
			{
				base.StartCoroutine(this.DoHandToDeckTransition(oldActor));
				if (oldActor.GetEntity() != null && oldActor.GetEntity().HasTag(GAME_TAG.IS_USING_TRADE_OPTION))
				{
					this.ActivateCharacterTradeEffects();
				}
			}
			else
			{
				oldActor.Destroy();
				this.m_actorReady = true;
			}
```

手牌到牌库过渡时检查此 tag。如果实体正在执行交易操作，调用 `ActivateCharacterTradeEffects()` 触发交易专属视觉特效。

### Card.cs -- Play 到 Deck 过渡 (行: 8029)

```csharp
		this.m_prevZone.AddLayoutBlocker();
		ZoneMgr.Get().FindZoneOfType<ZoneDeck>(this.m_zone.m_Side).AddLayoutBlocker();
		this.DoPlayToDeckTransition(oldActor);
		flag = true;
	}
	else if (this.m_prevZone is ZoneHand && this.m_zone is ZoneDeck && GameState.Get().IsPastBeginPhase())
	{
		if (!this.m_suppressHandToDeckTransition)
		{
			base.StartCoroutine(this.DoHandToDeckTransition(oldActor));
			if (oldActor.GetEntity() != null && oldActor.GetEntity().HasTag(GAME_TAG.IS_USING_TRADE_OPTION))
			{
				this.ActivateCharacterTradeEffects();
			}
		}
```

在 Play 到 Deck 过渡的回退分支中，再次出现相同模式 -- IS_USING_TRADE_OPTION 为 true 时触发交易特效。此代码路径覆盖了打出到牌库的 zone 迁移场景。

### Card.cs -- `DoHandToDeckTransition()` 协程 (行: 9534)

```csharp
	int defaultHandToDeckAnimationCount = deckZone.GetDefaultHandToDeckAnimationCount();
	deckZone.NotifyCardAnimationStart();
	deckZone.IncrementDefaultHandToDeckAnimationCount();
	deckZone.AddLayoutBlocker();
	if (!this.m_entity.IsTradeable() || !this.m_entity.HasTag(GAME_TAG.IS_USING_TRADE_OPTION))
	{
		float num = handZone.GetController().IsFriendlySide() ? 3f : -3f;
		Vector3 position = new Vector3(base.transform.position.x, base.transform.position.y, handZone.transform.position.z + num);
		iTween.MoveTo(base.gameObject, position, 1.75f);
		iTween.ScaleTo(base.gameObject, handZone.GetCardScale() * 1.5f, 1.75f);
		float num2 = 0.3f * (float)defaultHandToDeckAnimationCount;
		yield return new WaitForSeconds(1.85f + num2);
	}
	else
```

在交易动画协程中，同时检查 `IsTradeable()` 和 IS_USING_TRADE_OPTION。两者都满足时走交易专属动画路径（else 分支）；否则走默认的退库位移动画。

### HistoryManager.cs -- 历史记录创建 (行: 1096)

```csharp
	HistoryInfo targetInfo = currentEntry.GetTargetInfo();
	if (targetInfo != null)
	{
		tileLoadedCallbackData.m_childInfos.Add(targetInfo);
	}
	if (currentEntry.m_affectedCards.Count > 0)
	{
		tileLoadedCallbackData.m_childInfos.AddRange(currentEntry.m_affectedCards);
	}
	else if (originalEntity != null && originalEntity.IsTradeable() && originalEntity.IsControlledByOpposingSidePlayer() && sourceInfo.GetDuplicatedEntity().HasTag(GAME_TAG.IS_USING_TRADE_OPTION))
	{
		global::Entity originalEntity2 = this.CreateFakeHiddenEntity();
		HistoryInfo historyInfo = new HistoryInfo();
```

在历史记录 tile 加载时，如果实体是对方的可交易卡牌且正在交易，创建一个假隐藏实体来正确渲染历史记录条目。这个假实体确保交易操作在历史面板中正确显示。

### PowerSpellController.cs -- 法术特效控制 (行: 294)

```csharp
	else if (!entity.HasTag(GAME_TAG.IS_USING_TRADE_OPTION) && !entity.HasTag(GAME_TAG.IS_USING_FORGE_OPTION) && !entity.HasTag(GAME_TAG.IS_USING_PASS_OPTION))
	{
		result = card.GetPlayEffect(num);
	}
	return result;
```

在 PowerSpellController 的 `GetEffect()` 方法中，IS_USING_TRADE_OPTION 与 IS_USING_FORGE_OPTION、IS_USING_PASS_OPTION 一起被检查。当三个 option tag 都为 false 时使用正常打出特效；任一为 true 时跳过默认打出特效（因为它们走各自的特殊动画路径）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TRADEABLE | 1720 | 交易机制的前提 -- `IsTradeable()` 与 IS_USING_TRADE_OPTION 在多处共同检查 |
| IS_USING_FORGE_OPTION | 2869 | 同为 PowerSpellController 中检查的 option tag -- 共同抑制正常打出特效 |
| IS_USING_PASS_OPTION | 3185 | 同为 PowerSpellController 中检查的 option tag -- 共同抑制正常打出特效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 实体未在执行交易操作 -- 正常行为 |
| 非零 (1) | 实体正在使用可交易选项 -- 触发交易特效和动画路径 |

写入由服务端控制。推测此 tag 在交易动作执行期间短暂存在，交易完成后被清除或重置。
