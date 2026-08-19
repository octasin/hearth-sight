# SHOULD_TRACK_DECK_COST_COUNT (4700)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites | `_classify.py` → depth: standard
> `_query_dbf_tag.py` → 1 record (CARD_TAG) | `_query_card_tag.py` → 1 card
> 🔵 客户端可验证（HasTag 存在）

## 机制

标记一张卡牌需要在套牌编辑界面显示"套牌费用计数"追踪器。与 `SHOULD_TRACK_DECK_COST`（4626，追踪总费用值）成对使用——本 tag 追踪的是**费用计数**（卡牌张数/次数），而非费用总和的数值。

在套牌编辑界面（CollectionDeckTileActor / DeckTrayCardListContent）中，当前套牌的卡牌实体定义（EntityDef）被检查是否携带此 tag。有则触发 `SetupEliseRequirementTracker()` / `UpdateEliseRequirementTracker()`，读取套牌的 `GetTotalDeckMinionCostCount()`（而非 `GetTotalDeckMinionCost()`）作为追踪值填入 UI。

从方法命名（"Elise"）推测，此 tag 与伊莉斯（Elise）相关卡牌的套牌构筑条件有关。值语义：布尔标记——有此 tag 即表示需要追踪。1 条 CARD_TAG 记录，值固定为 1。

### 值的来源

dbf 静态配置（CARD_TAG 表，cardId=117762）。卡牌定义时即确定，对局中不变化。

### 生命周期

仅在套牌编辑阶段（非对局中）被读取。每次刷新套牌列表或添加/移除卡牌时，遍历卡牌实体定义检查 HasTag，更新追踪器 UI。

## 代码引用

### CollectionDeckTileActor.cs — `SetupEliseRequirementTracker()`（行：630-634）
```csharp
EntityDef entityDef = this.m_slot.GetEntityDef();
if (entityDef == null || !entityDef.HasTag(GAME_TAG.SHOULD_TRACK_DECK_COST_COUNT))
{
	return false;
}
int currentCount = dataModel.CurrentCount;
if (deck != null)
{
	SideboardDeck sideboardDeck = deck as SideboardDeck;
	if (sideboardDeck != null)
	{
		deck = sideboardDeck.MainDeck;
	}
	currentCount = deck.GetTotalDeckMinionCostCount();
	dataModel.CurrentCount = currentCount;
	dataModel.Premium = this.m_premiumType;
}
```
检查 EntityDef 是否带此 tag。有则从套牌读取 `GetTotalDeckMinionCostCount()` 作为当前计数，初始化 Elise 需求追踪器。注意与 `SHOULD_TRACK_DECK_COST`（调用 `GetTotalDeckMinionCost()`）的区别。

### DeckTrayCardListContent.cs — 套牌费用追踪更新（行：865-868）
```csharp
if (trackedDeckBuildingRequirementDataModel2 != null && entityDef4 != null && entityDef4.HasTag(GAME_TAG.SHOULD_TRACK_DECK_COST_COUNT))
{
	trackedDeckBuildingRequirementDataModel2.CurrentCount = 0;
	trackedDeckBuildingRequirementDataModel2.CurrentCount = totalDeckMinionCostCount;
}
```
遍历所有追踪需求，对带此 tag 的卡牌将 `CurrentCount` 设为套牌的 `totalDeckMinionCostCount`。

### DeckTrayCardListContent.cs — 套牌卡牌格子更新（行：882-888）
```csharp
if (orAddCardTileVisual2 != null && slots[j].GetEntityDef().HasTag(GAME_TAG.SHOULD_TRACK_DECK_COST_COUNT))
{
	CollectionDeckTileActor actor3 = orAddCardTileVisual2.GetActor();
	if (actor3 != null)
	{
		actor3.UpdateEliseRequirementTracker(totalDeckMinionCostCount);
	}
}
```
对每个卡牌格子检查 HasTag，带此 tag 则调用 `UpdateEliseRequirementTracker()` 更新该卡牌的追踪器显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SHOULD_TRACK_DECK_COST | 4626 | 同一代码块中的成对 tag——追踪总费用值（调用 GetTotalDeckMinionCost），本 tag 追踪费用计数（调用 GetTotalDeckMinionCostCount） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不追踪——卡牌不需要显示套牌费用计数追踪器 |
| 1 | 追踪——在套牌编辑界面显示 Elise 费用计数追踪器，值来源于 `GetTotalDeckMinionCostCount()` |
