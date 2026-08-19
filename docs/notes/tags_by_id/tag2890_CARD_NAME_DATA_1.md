# CARD_NAME_DATA_1 (2890)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 4 files, 9 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

CARD_NAME_DATA_1 是一个多用途的卡牌名称相关数据字段，主要服务于佣兵（Mercenaries）系统的技能/装备层级显示和卡牌名称的格式化生成。

该 tag 在两个子系统中有独立的语义：

1. **卡牌名称格式化**（CardTextBuilder）：`BuildCardName()` 方法将 CARD_NAME_DATA_1 的值作为格式化参数传入 `GetDefaultCardName()` 的结果中。推测某些卡牌的默认名称模板包含占位符（如 `{0}`），CARD_NAME_DATA_1 的值会替换该占位符，用于显示等级/层级数字。

2. **佣兵神话等级显示**（CollectionUtils）：在佣兵收藏界面，`PopulateCardNameData()` 将佣兵技能的能力等级（LETTUCE_ABILITY_TIER）或装备等级（LETTUCE_EQUIPMENT_TIER）写入 CARD_NAME_DATA_1。在神话升级流程中（`PopluateMythicBonusesOnCardDataModel`），该 tag 被设为 `mythicLevel` 值。

3. **大头卡显示判断**（BigCard）：`ShouldActorUseEntity()` 检查 CARD_NAME_DATA_1，有该 tag 的实体强制使用 entity 而非 entityDef 来渲染大头卡——这是因为动态名称需要从 entity 实例获取而非静态定义。

4. **名称变更检测**（Entity）：`IsNameChange()` 将 CARD_NAME_DATA_1 与 ZONE、ENTITY_ID、CARDTYPE、ZONE_POSITION、OVERRIDECARDNAME 一起列为触发名称变更检测的 tag——当该 tag 值变化时，UI 层重新渲染卡牌名称。

dbf 中无记录，该 tag 的值完全由客户端代码在运行时写入。

### 值的来源

客户端代码运行时写入——CollectionUtils 从 LETTUCE_ABILITY_TIER 或 LETTUCE_EQUIPMENT_TIER 获取值后写入卡牌数据模型；神话升级流程中写入神话等级数值。

### 生命周期

**写入**：主要在佣兵收藏界面（CollectionUtils）——`PopulateCardNameData` 从 LETTUCE_ABILITY_TIER/EQUIPMENT_TIER 读取后写入；神话/宝藏升级流程写入等级数值。写入方集中于收藏/组牌界面代码。

**读取**：BigCard 在对局内渲染大头卡时检查此 tag（HasTag 决定走 entity 还是 entityDef 路径）；CardTextBuilder 在构建卡牌名称时读取格式化；`IsNameChange` 检测 tag 变更以触发 UI 重绘。

**区分**：写入发生在收藏界面，但消费（读取）同时存在于对局内（BigCard、CardTextBuilder）和收藏界面（CollectionUtils 自身的数据模型）。对局内不会新写入此 tag——对局中的实体如果拥有此 tag，是因为卡牌定义中预设了该值。

## 代码引用

### BigCard.cs — `ShouldActorUseEntity()`（行：2144-2147）

```csharp
private bool ShouldActorUseEntity(Entity entity)
{
	return entity.IsHidden() || (entity.GetZone() == TAG_ZONE.PLAY || entity.GetZone() == TAG_ZONE.SECRET) || (entity.GetZone() == TAG_ZONE.HAND && entity.GetCardTextBuilder().ShouldUseEntityForTextInHand()) || entity.IsDormant() || (entity.IsSideQuest() || entity.IsSigil() || entity.IsSecret() || entity.IsObjective()) || (entity.IsCardButton() && !entity.IsBattlegroundHeroBuddy()) || (GameMgr.Get().IsSpectator() && entity.GetZone() == TAG_ZONE.HAND && entity.GetController().IsOpposingSide()) || (entity.GetZone() == TAG_ZONE.HAND && TeammateBoardViewer.Get() != null && TeammateBoardViewer.Get().IsActorTeammates(entity.GetCard().GetActor())) || entity.HasTag(GAME_TAG.CARD_NAME_DATA_1) || entity.HasTag(GAME_TAG.IS_A_SHOP_CHOICE_CARD);
}
```

**消费代码**：在多个条件中，`entity.HasTag(GAME_TAG.CARD_NAME_DATA_1)` 作为最终条件之一——只要实体拥有此 tag，就使用 entity 实例渲染大头卡（而非 entityDef）。

### BigCard.cs — `ShouldActorUseEntityDef()`（行：2150-2153）

```csharp
private bool ShouldActorUseEntityDef(Entity entity)
{
	return !entity.IsHidden() && (!entity.IsCardButton() || entity.IsBattlegroundHeroBuddy()) && !entity.IsDormant() && entity.GetZone() != TAG_ZONE.SECRET && (!GameMgr.Get().IsSpectator() || entity.GetZone() != TAG_ZONE.HAND || !entity.GetController().IsOpposingSide()) && (entity.GetZone() != TAG_ZONE.HAND || !(TeammateBoardViewer.Get() != null) || !TeammateBoardViewer.Get().IsActorTeammates(entity.GetCard().GetActor())) && !entity.HasTag(GAME_TAG.CARD_NAME_DATA_1);
}
```

**消费代码**：与 `ShouldActorUseEntity()` 互补——末尾的 `!entity.HasTag(GAME_TAG.CARD_NAME_DATA_1)` 确保有该 tag 的实体不通过 entityDef 路径渲染大头卡。

### CardTextBuilder.cs — `BuildCardName(Entity)`（行：95-101）

```csharp
public virtual string BuildCardName(Entity entity)
{
	return TextUtils.TryFormat(CardTextBuilder.GetDefaultCardName(entity.GetEntityDef()), new object[]
	{
		entity.GetTag(GAME_TAG.CARD_NAME_DATA_1)
	});
}
```

**消费代码**：从 entity 读取 CARD_NAME_DATA_1 的值，作为格式化参数传入卡牌名称模板。`TryFormat` 使用 `string.Format` 语义——如果默认名称包含 `{0}` 占位符，该 tag 的值将替换占位符。

### CardTextBuilder.cs — `BuildCardName(EntityDef)`（行：104-110）

```csharp
public virtual string BuildCardName(EntityDef entityDef)
{
	return TextUtils.TryFormat(CardTextBuilder.GetDefaultCardName(entityDef), new object[]
	{
		entityDef.GetTag(GAME_TAG.CARD_NAME_DATA_1)
	});
}
```

**消费代码**：同样从 EntityDef 读取 CARD_NAME_DATA_1 作为名称格式化参数。EntityDef 版本用于静态定义场景（如收藏界面）。

### CollectionUtils.cs — `PopluateMythicBonusesOnCardDataModel` (ability)（行：543）

```csharp
CollectionUtils.UpdateCardTag(cardDataModel, GAME_TAG.CARD_NAME_DATA_1, 0, (int)mythicLevel, false, false, false);
```

**消费代码**：在佣兵技能（ability）的神话升级流程中，将 CARD_NAME_DATA_1 的值设置为当前的神话等级（mythicLevel）。

### CollectionUtils.cs — `PopluateMythicBonusesOnCardDataModel` (equipment)（行：575）

```csharp
CollectionUtils.UpdateCardTag(cardDataModel, GAME_TAG.CARD_NAME_DATA_1, 0, (int)mythicLevel, false, false, false);
```

**消费代码**：在佣兵装备（equipment）的神话升级流程中，同样将 CARD_NAME_DATA_1 设为神话等级。参数 `0` 是初始值，`(int)mythicLevel` 是最终值，后三个 `false` 表示非引用 tag、非关键词 tag。

### CollectionUtils.cs — 宝藏升级中的写入（行：1418）

```csharp
CollectionUtils.UpdateCardTag(cardDataModel, GAME_TAG.CARD_NAME_DATA_1, 0, num + 1, false, false, false);
```

**消费代码**：在佣兵宝藏（treasure）升级流程中，写入值为 `num + 1`（升级后的等级）。与神话升级流程类似，都是将升级后的层级数值写入此 tag。

### CollectionUtils.cs — `PopulateCardNameData()`（行：1455-1471）

```csharp
public static void PopulateCardNameData(EntityDef entityDef, CardDataModel cardDataModel)
{
	int tag;
	if (entityDef.IsLettuceEquipment())
	{
		tag = entityDef.GetTag(GAME_TAG.LETTUCE_EQUIPMENT_TIER);
	}
	else
	{
		tag = entityDef.GetTag(GAME_TAG.LETTUCE_ABILITY_TIER);
	}
	cardDataModel.GameTagOverrides.Add(new GameTagValueDataModel
	{
		GameTag = GAME_TAG.CARD_NAME_DATA_1,
		Value = tag
	});
}
```

**消费代码**：核心写入逻辑。根据实体类型（装备或技能），从对应的 TIER tag 读取层级值，写入 CARD_NAME_DATA_1 作为 GameTagOverrides 覆盖项。这解释了数据流向：`LETTUCE_ABILITY_TIER` / `LETTUCE_EQUIPMENT_TIER` → `CARD_NAME_DATA_1` → `CardTextBuilder.BuildCardName()`。

### Entity.cs — `IsNameChange()`（行：1400-1415）

```csharp
private bool IsNameChange(TagDelta change)
{
	GAME_TAG tag = (GAME_TAG)change.tag;
	if (tag <= GAME_TAG.CARDTYPE)
	{
		if (tag - GAME_TAG.ZONE > 1 && tag != GAME_TAG.ENTITY_ID && tag != GAME_TAG.CARDTYPE)
		{
			return false;
		}
	}
	else if (tag != GAME_TAG.ZONE_POSITION && tag != GAME_TAG.OVERRIDECARDNAME && tag != GAME_TAG.CARD_NAME_DATA_1)
	{
		return false;
	}
	return true;
}
```

**消费代码**：CARD_NAME_DATA_1 与 ZONE_POSITION、OVERRIDECARDNAME 并列作为名称变更的触发条件（在 tag > CARDTYPE 的分支中）。当该 tag 的值变化时，`IsNameChange` 返回 true，触发 UI 层的名称重新渲染。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_ABILITY_TIER | 2493 | CARD_NAME_DATA_1 的值来源——`PopulateCardNameData()` 从该 tag 读取技能层级并写入 |
| LETTUCE_EQUIPMENT_TIER | 2494 | CARD_NAME_DATA_1 的值来源——装备层级，与 LETTUCE_ABILITY_TIER 互斥选择 |
| OVERRIDECARDNAME | 781 | 同 `IsNameChange()` 分支——与 CARD_NAME_DATA_1、ZONE_POSITION 并列触发名称变更检测 |
| IS_A_SHOP_CHOICE_CARD | 4486 | 同 `ShouldActorUseEntity()` 条件——与 CARD_NAME_DATA_1 并列触发 entity 渲染路径（非 entityDef 路径） |

## 值语义

**类型**：数值（整数）

用途随上下文变化：
- 佣兵收藏界面：技能/装备的当前等级（从 LETTUCE_ABILITY_TIER 或 LETTUCE_EQUIPMENT_TIER 复制）
- 神话升级流程：当前的神话等级
- 卡牌名称格式化：替换名称模板中的 `{0}` 占位符
- BigCard 渲染：有值即触发 entity 渲染路径（非零检查）
