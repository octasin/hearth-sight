# BACON_SKIN_PARENT_ID (2039)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 3 files, 6 call sites
> **🔵 客户端可验证**（GetTag、HasTag 存在）
> `_query_dbf_tag.py` → 628 records (CARD_TAG.json) | `_query_card_tag.py` → 628 cards

## 机制

此 tag 存储酒馆战棋英雄皮肤对应父英雄的数据库 ID（Card DBID）。每个英雄皮肤（标记了 `BACON_SKIN` 的卡牌）通过此 tag 指向其基础英雄卡牌，使客户端能以父英雄的身份信息来处理皮肤。

客户端在三个文件中消费此 tag：

1. **皮肤排序**（`CollectibleCardBaconHeroesFilter`）：在英雄皮肤列表排序时，皮肤卡通过此 tag 查找父英雄的 Card DBID，然后用父英雄的名称（而非皮肤自己的名称）进行排序比较，确保皮肤和其父英雄在列表中相邻显示。

2. **英雄伙伴查询**（`Entity.GetHeroBuddyCardId()`）：当需要查找皮肤英雄的伙伴卡时，先检查 `HasTag(BACON_SKIN) && HasTag(BACON_SKIN_PARENT_ID)`，然后通过父英雄的 DBID 查找伙伴卡（因为伙伴卡绑定在基础英雄上，而非皮肤上）。

3. **双打模式确认**（`TB_BaconShop`）：在酒馆战棋双打（Duos）模式的选择确认逻辑中，通过检查此 tag 的值是否匹配特定的父英雄 DBID（104981、104982，对应 Cho'Gall 的两种形态），来决定是否需要双重确认。

值由 dbf 静态配置（628 条 CARD_TAG 记录）。推测由服务端从 dbf 下发到卡牌实体。

## 代码引用

### CollectibleCardBaconHeroesFilter.cs — `HeroSkinComparerAllMode.Compare()`（行：164-175）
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
```
皮肤卡通过 `BACON_SKIN_PARENT_ID` 查找父英雄的 DBID，再转换为 CardId 获取父英雄名称用于排序。

### Entity.cs — `GetHeroBuddyCardId()`（行：2025-2031）
```csharp
		if (base.HasTag(GAME_TAG.BACON_SKIN) && base.HasTag(GAME_TAG.BACON_SKIN_PARENT_ID))
		{
			int tag = base.GetTag(GAME_TAG.BACON_SKIN_PARENT_ID);
			using (DefLoader.DisposableFullDef fullDef = DefLoader.Get().GetFullDef(tag))
			{
```
皮肤英雄查找伙伴时通过父英雄 ID 间接查找，因为伙伴卡绑定在基础英雄而非皮肤上。

### TB_BaconShop.cs — `HeroRequiresDoubleConfirmation()`（行：688）
```csharp
		return mulliganHeroEntity != null && (mulliganHeroEntity.GetEntityDef().GetCardId() == "BGDUO_HERO_222" || mulliganHeroEntity.GetEntityDef().GetCardId() == "BGDUO_HERO_223" || mulliganHeroEntity.GetTag(GAME_TAG.BACON_SKIN_PARENT_ID) == 104981 || mulliganHeroEntity.GetTag(GAME_TAG.BACON_SKIN_PARENT_ID) == 104982);
```
双打模式中，通过父英雄 ID 判定是否是需要双重确认的特殊英雄（Cho'Gall 形态）。

### TB_BaconShop.cs — `GetMultiStepMulliganConfirmButtonText()`（行：698）
```csharp
		if (mulliganHeroEntity.GetEntityDef().GetCardId() == "BGDUO_HERO_222" || mulliganHeroEntity.GetEntityDef().GetCardId() == "BGDUO_HERO_223" || mulliganHeroEntity.GetTag(GAME_TAG.BACON_SKIN_PARENT_ID) == 104981 || mulliganHeroEntity.GetTag(GAME_TAG.BACON_SKIN_PARENT_ID) == 104982)
```
获取多步骤确认按钮文本时也使用同样的父英雄 ID 检查。

### GAME_TAG.cs — 枚举定义（行：471）
```csharp
	BACON_SKIN_PARENT_ID,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SKIN | 2038 | 前置条件——先有 BACON_SKIN 标记，再有 BACON_SKIN_PARENT_ID 指向父英雄 |
| BACON_BOB_SKIN | 2049 | 同系统——鲍勃皮肤，类似的皮肤标记但无 PARENT_ID（鲍勃皮肤不关联英雄） |

## 值语义

**类型**：数值（database ID 引用）

此 tag 的值是父英雄卡牌的 Card DBID（整数）。628 条 CARD_TAG 记录，每个皮肤卡指向其对应的基础英雄。已知特定值：104981 和 104982 对应 Cho'Gall 的两种形态。值由 dbf 静态配置。

## dbf

628 条 CARD_TAG 记录，全部 628 条对应不同的英雄皮肤卡（cardId），值为其父英雄的 DBID。无 `isReferenceTag` 或 `isPowerKeywordTag` 标记。
