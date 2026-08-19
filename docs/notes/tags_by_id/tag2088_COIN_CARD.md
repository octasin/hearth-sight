# COIN_CARD (2088)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 5 files, 5 call sites
> **🔵 客户端可验证**（HasTag 存在）
> `_query_dbf_tag.py` → 60 records (CARD_TAG.json) | `_query_card_tag.py` → 60 cards

## 机制

此 tag 是一个布尔标记，标识一张卡牌为外观硬币（cosmetic coin）——即替代默认硬币卡背的硬币皮肤。此 tag 不直接参与对局逻辑，而是驱动客户端的奖励系统、收藏导航和手牌布局。

客户端在五个位置消费此 tag：

1. **奖励文本定制**（`CardReward`）：当发放随机卡牌奖励时，如果卡牌实体含有 `COIN_CARD` tag，奖励标题显示为硬币专属文本（"GLUE_GENERIC_RANDOM_COIN_SCROLL_TITLE"），而非通用卡牌奖励标题。

2. **快速装备**（`CardRewardData`）：硬币卡奖励支持"快速装备"（ForceQuickEquip）——获得硬币后直接设为当前使用的硬币外观，无需手动装备。

3. **进度奖励自动收藏**（`RewardScroll`）：在进度系统中，当玩家领取含有 `COIN_CARD` 的奖励时，自动将该硬币设为收藏中的最爱硬币（`SetFavoriteCosmeticCoin()`）。

4. **收藏导航**（`RewardUtils`）：点击硬币卡奖励时，导航到硬币收藏页（而非普通卡牌收藏页），通过 `CosmeticCoinManager` 获取对应的硬币 ID。

5. **手牌布局**（`TooltipPanelManager`）：在换牌（Mulligan）阶段计算手牌位置时，排除含有 `COIN_CARD` 的实体（硬币不计入手牌位置计算），因为硬币始终在最右侧。

值由 dbf 静态配置（60 条 CARD_TAG 记录）。推测由服务端从 dbf 下发到卡牌实体。

## 代码引用

### CardReward.cs — `SetGenericRandomCardRewardText()`（行：454-462）
```csharp
	private void SetGenericRandomCardRewardText(EntityDef entityDef)
	{
		string headline;
		if (entityDef != null && entityDef.HasTag(GAME_TAG.COIN_CARD))
		{
			headline = GameStrings.Get("GLUE_GENERIC_RANDOM_COIN_SCROLL_TITLE");
		}
		else
		{
```
随机卡牌奖励中，硬币卡使用专属标题文本。

### CardRewardData.cs — `ForceQuickEquipAllowed()`（行：131-136）
```csharp
	public override bool ForceQuickEquipAllowed()
	{
		DefLoader defLoader = DefLoader.Get();
		EntityDef entityDef = (defLoader != null) ? defLoader.GetEntityDef(this.CardID) : null;
		return (entityDef != null && entityDef.HasTag(GAME_TAG.COIN_CARD)) || base.ForceQuickEquipAllowed();
	}
```
硬币卡奖励允许快速装备（获得后直接使用）。

### RewardScroll.cs — 进度奖励处理（行：266-280）
```csharp
				if (itemType == RewardItemType.CARD)
				{
					DefLoader defLoader = DefLoader.Get();
					EntityDef entityDef = (defLoader != null) ? defLoader.GetEntityDef(soloItem.Card.CardId) : null;
					if (entityDef == null || !entityDef.HasTag(GAME_TAG.COIN_CARD))
					{
						return;
					}
					CardDataModel card = soloItem.Card;
					if (card != null)
					{
						CosmeticCoinManager.Get().SetFavoriteCosmeticCoin(card.CardId, true);
						return;
					}
```
进度奖励中的硬币卡自动设为最爱硬币外观。

### RewardUtils.cs — 收藏导航（行：2003-2013）
```csharp
			if (entityDef != null && entityDef.HasTag(GAME_TAG.COIN_CARD))
			{
				return new string[]
				{
					"collectionmanager",
					string.Format("{0}:{1}", "coins", CosmeticCoinManager.Get().GetCoinIdFromCoinCard(reward.Card.CardId))
				};
```
点击硬币奖励时导航到硬币收藏页。

### TooltipPanelManager.cs — 手牌位置计算（行：1082-1088）
```csharp
				Entity entity = card.GetEntity();
				if (entity != null && !entity.HasTag(GAME_TAG.COIN_CARD))
				{
					num++;
				}
```
换牌阶段，排除硬币实体以正确计算手牌中其他卡牌的位置。

### GAME_TAG.cs — 枚举定义（行：723）
```csharp
	COIN_CARD = 2088,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SKIN | 2038 | 同模式——外观类 tag，通过 dbf 标记物品为特定外观类型 |

## 值语义

**类型**：布尔（存在性标记）

| 值 | 含义 |
|----|------|
| 1（存在） | 此卡牌为外观硬币 |
| 0 或不存在 | 非硬币卡 |

60 条 CARD_TAG 记录均值为 1。客户端通过 HasTag 检查存在性。

## dbf

60 条 CARD_TAG 记录，全部 60 条对应不同的硬币卡（cardId），全部值为 1。无 `isReferenceTag` 或 `isPowerKeywordTag` 标记。
