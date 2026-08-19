# BACON_SKIN (2038)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 4 files, 6 call sites
> **🔵 客户端可验证**（HasTag 存在）
> `_query_dbf_tag.py` → 585 records (CARD_TAG.json 584, SUBSET_RULE.json 1) | `_query_card_tag.py` → 584 cards

## 机制

此 tag 是一个布尔标记，标识一张卡牌为酒馆战棋（Battlegrounds）英雄皮肤——即某个酒馆战棋英雄的替代外观。推测此 tag 不直接控制对局内行为（所有已知代码引用均在收藏/UI/奖励系统中），而是驱动客户端的收藏管理、UI 过滤、奖励处理等系统的皮肤识别逻辑。

客户端在四个文件中消费此 tag：

1. **收藏可见性**（`BaconCollectionCardVisual`）：在查看酒馆战棋英雄皮肤收藏时，通过 `HasTag(BACON_SKIN)` 判断是否为皮肤卡。如果是皮肤且玩家未拥有，则不显示为"已在收藏中"。

2. **英雄过滤列表**（`CollectibleCardBaconHeroesFilter`）：在构建酒馆战棋英雄卡牌列表时，用此 tag 区分皮肤和基础英雄。皮肤卡的拥有状态通过 `OwnsBattlegroundsHeroSkin()` 检查，基础英雄直接标记为拥有。在排序时，皮肤卡通过 `BACON_SKIN_PARENT_ID` 查找父英雄的名称进行比较。

3. **英雄伙伴查询**（`Entity`）：在 `GetHeroBuddyCardId()` 中，先检查 `HasTag(BACON_SKIN) && HasTag(BACON_SKIN_PARENT_ID)`，如果成立则用父英雄 ID 查找伙伴卡。推测皮肤实体本身不直接关联伙伴，需通过父英雄间接查找。

4. **奖励可用性**（`RewardUtils`）：在处理卡牌奖励时，如果奖励卡含有此 tag（或 `BACON_BOB_SKIN`）且酒馆战棋模块未下载完成，则该奖励不可用（防止在未安装 BGS 的环境下发皮肤奖励）。

此 tag 的值来自 dbf 静态配置：584 条 CARD_TAG 记录（全部值为 1），外加 1 条 SUBSET_RULE 记录。推测由服务端从 dbf 下发。

## 代码引用

### BaconCollectionCardVisual.cs — `IsInCollection()`（行：49-56）
```csharp
		CollectionUtils.ViewMode visualType = base.GetVisualType();
		if (visualType == CollectionUtils.ViewMode.BATTLEGROUNDS_GUIDE_SKINS)
		{
			return CollectionManager.Get().OwnsBattlegroundsGuideSkin(cardId);
		}
		if (visualType == CollectionUtils.ViewMode.BATTLEGROUNDS_HERO_SKINS)
		{
			return !entityDef.HasTag(GAME_TAG.BACON_SKIN) || CollectionManager.Get().OwnsBattlegroundsHeroSkin(cardId);
		}
```
在查看英雄皮肤收藏时，有 BACON_SKIN 的卡需要检查实际拥有状态；无此 tag 则视为非皮肤（基础英雄），直接通过。

### CollectibleCardBaconHeroesFilter.cs — 英雄列表构建（行：31-41）
```csharp
		EntityDef entityDef = DefLoader.Get().GetEntityDef(text);
		CollectibleCard collectibleCard = new CollectibleCard(GameUtils.GetCardRecord(text), entityDef, TAG_PREMIUM.NORMAL);
		if (entityDef.HasTag(GAME_TAG.BACON_SKIN))
		{
			collectibleCard.OwnedCount = (CollectionManager.Get().OwnsBattlegroundsHeroSkin(collectibleCard.CardId) ? 1 : 0);
		}
		else
		{
			collectibleCard.OwnedCount = 1;
		}
```
皮肤卡的拥有状态通过皮肤所有权系统检查，基础英雄直接计为已拥有。

### CollectibleCardBaconHeroesFilter.cs — `HeroSkinComparerAllMode.Compare()`（行：164-178）
```csharp
		bool flag = card1.GetEntityDef().HasTag(GAME_TAG.BACON_SKIN);
		if (flag)
		{
			int tag = card1.GetEntityDef().GetTag(GAME_TAG.BACON_SKIN_PARENT_ID);
			string text2 = GameUtils.TranslateDbIdToCardId(tag, false);
			if (text2 == null)
			{
				Debug.LogError(string.Format("...Could not find card with asset ID {0} in our card manifest", tag));
				return 0;
			}
			text = GameUtils.GetCardRecord(text2).Name;
		}
		string name2 = card2.Name;
		string text3 = name2;
		bool flag2 = card2.GetEntityDef().HasTag(GAME_TAG.BACON_SKIN);
```
皮肤卡排序时，通过 `BACON_SKIN_PARENT_ID` 查找父英雄，用父英雄名称进行比较（而非皮肤自己的名称）。

### Entity.cs — `GetHeroBuddyCardId()`（行：2023-2031）
```csharp
	public virtual int GetHeroBuddyCardId()
	{
		if (base.HasTag(GAME_TAG.BACON_SKIN) && base.HasTag(GAME_TAG.BACON_SKIN_PARENT_ID))
		{
			int tag = base.GetTag(GAME_TAG.BACON_SKIN_PARENT_ID);
			using (DefLoader.DisposableFullDef fullDef = DefLoader.Get().GetFullDef(tag))
			{
```
获取英雄伙伴卡时，皮肤实体需先通过 BACON_SKIN 和 BACON_SKIN_PARENT_ID 验证，然后通过父英雄查找伙伴。

### RewardUtils.cs — 奖励可用性检查（行：574-580）
```csharp
				case Reward.Type.CARD:
				{
					CardRewardData cardRewardData = rewardData as CardRewardData;
					if ((GameUtils.GetCardHasTag(cardRewardData.CardID, GAME_TAG.BACON_SKIN) || GameUtils.GetCardHasTag(cardRewardData.CardID, GAME_TAG.BACON_BOB_SKIN)) && !gameDownloadManager.IsModuleReadyToPlay(DownloadTags.Content.Bgs))
					{
						flag2 = false;
					}
```
皮肤奖励在酒馆战棋模块未安装时标记为不可用。

### GAME_TAG.cs — 枚举定义（行：469）
```csharp
	BACON_SKIN = 2038,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SKIN_PARENT_ID | 2039 | 强关联——皮肤卡通过此 tag 查找父英雄。两者常一起检查（`HasTag(BACON_SKIN) && HasTag(BACON_SKIN_PARENT_ID)`） |
| BACON_BOB_SKIN | ? | 同系统——鲍勃皮肤标记，与 BACON_SKIN 在 RewardUtils 中并列检查 |

## 值语义

**类型**：布尔（存在性标记）

| 值 | 含义 |
|----|------|
| 1（存在） | 此卡牌为酒馆战棋英雄皮肤 |
| 0 或不存在 | 非皮肤——为基础英雄或其他卡牌 |

584 条 CARD_TAG 记录全部值为 1。SUBSET_RULE 记录通过 `m_tagId=2038, m_minValue=1, m_maxValue=1` 筛选包含此 tag 的卡牌到某个子集中。客户端均通过 HasTag 检查存在性。

## dbf

584 条 CARD_TAG 记录 + 1 条 SUBSET_RULE 记录。CARD_TAG 中：584 条记录对应 584 个唯一 cardId，全部值为 1。SUBSET_RULE 中使用 `m_ruleType=1`（is tag），`m_tagId=2038`，`m_minValue=m_maxValue=1`——将含有 BACON_SKIN 的卡牌纳入某个子集（m_subsetId=15632）。无 `isReferenceTag` 或 `isPowerKeywordTag` 标记。
