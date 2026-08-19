# TRANSFORMED_FROM_CARD (435)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 4 files, 5 call sites | 🔵 客户端可验证
> `_query_dbf_tag.py` → 20 records (CARD_TAG 20) | `_query_card_tag.py` → 20 cards

## 机制

TRANSFORMED_FROM_CARD 记录一张卡牌在变形前**原卡牌的 DBID**。当卡牌因变形效果（如变色龙卡扎库斯、分裂软泥等）替换为另一张卡时，此 tag 存储源卡牌的数据库 ID，供客户端在多处消费：历史记录面板展示变形前后的卡牌、变形动画的播放逻辑、以及 zone 变更冲突检测。

写入方未在客户端代码中——推测由服务端 power 脚本在变形时写入源卡牌 DBID。客户端不写入此 tag，仅读取。推测对局中一旦设置就不会再变化（一张卡只变形一次；再次变形时此值指向第一次变形的源卡牌），但此行为由服务端控制，客户端未确认。

### TooltipPanelManager 中的 SHIFTING 关键词渲染

在 TooltipPanelManager.cs 中，SHIFTING 系列 tag 的关键词提示渲染需要查找变形前的卡牌信息——通过读取 TRANSFORMED_FROM_CARD 获取源实体定义，从而决定 SHIFTING 关键词显示什么附加文本。

## 代码引用

### HistoryManager.cs — `CreatePreTransformedEntity()`（行：67）

```csharp
// Token: 0x060053C7 RID: 21447 RVA: 0x002C02C0 File Offset: 0x002BE4C0
private global::Entity CreatePreTransformedEntity(global::Entity entity)
{
	int tag = entity.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD);
	if (tag == 0)
	{
		return null;
	}
	string text = GameUtils.TranslateDbIdToCardId(tag, false);
	if (string.IsNullOrEmpty(text))
	{
		return null;
	}
	global::Entity entity2 = new global::Entity();
	EntityDef entityDef = DefLoader.Get().GetEntityDef(text);
	entity2.InitCard();
	entity2.ReplaceTags(entityDef.GetTags());
	entity2.LoadCard(text, null, false);
```

读取 TRANSFORMED_FROM_CARD 的 DBID 值 → 通过 `GameUtils.TranslateDbIdToCardId` 转为 cardId → 创建变形前的实体用于历史记录面板展示。

### HistoryManager.cs — `CreateTransformTile()`（行：1147）

```csharp
// Token: 0x060053E8 RID: 21480 RVA: 0x002C1580 File Offset: 0x002BF780
public void CreateTransformTile(global::Entity duplicatedEntity, global::Entity originalEntity)
{
	if (duplicatedEntity == null || originalEntity == null)
	{
		return;
	}
	int tag = duplicatedEntity.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD);
	if (tag == 0)
	{
		return;
	}
	if (string.IsNullOrEmpty(GameUtils.TranslateDbIdToCardId(tag, false)))
	{
		return;
	}
	global::Entity originalEntity2 = this.CreatePreTransformedEntity(duplicatedEntity);
	HistoryInfo historyInfo = new HistoryInfo();
	historyInfo.SetOriginalEntity(originalEntity2);
	historyInfo.DuplicateEntity(true, true);
	global::Entity originalEntity3 = this.CreateFakeEntity(originalEntity);
	HistoryInfo historyInfo2 = new HistoryInfo();
```

历史记录面板中为变形创建专门的 tile：读取 TRANSFORMED_FROM_CARD → 构建变形前的 fake entity → 并排展示变形前与变形后。

### PowerProcessor.cs — 变形时取消 spell 播放（行：1982）

```csharp
	PowerTaskList powerTaskList = (this.GetPowerQueue().Count > 0) ? this.GetPowerQueue().Peek() : null;
	if (powerTaskList != null && powerTaskList.GetParent() == taskList)
	{
		return;
	}
	global::Entity sourceEntity = taskList.GetSourceEntity(true);
	if (sourceEntity == null)
	{
		return;
	}
	if (!sourceEntity.HasTag(GAME_TAG.TRANSFORMED_FROM_CARD))
	{
		return;
	}
	if (sourceEntity.GetCardType() != TAG_CARDTYPE.SPELL)
	{
		return;
	}
	Card card = sourceEntity.GetCard();
	if (card == null)
	{
		return;
	}
	card.DeactivatePlaySpell();
```

当实体有 TRANSFORMED_FROM_CARD tag 且卡牌类型为 SPELL 时，取消该实体的 play spell 动画——变形生成的 spell 不应播放使用动画。

### TooltipPanelManager.cs — SHIFTING 关键词提示（行：1970）

```csharp
					if (tag == GAME_TAG.SHIFTING_MINION || tag == GAME_TAG.SHIFTING_WEAPON || tag == GAME_TAG.SHIFTING_SPELL || tag == GAME_TAG.SHIFTING_TOP || tag == GAME_TAG.SHIFTING)
					{
						int tag8 = entityBase.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD);
						if (tag8 == 0)
						{
							return false;
						}
						EntityDef entityDef = DefLoader.Get().GetEntityDef(tag8, true);
						string text10 = GameStrings.Get(GameStrings.GetKeywordTextKey(tag));
						if (tag8 == 102614)
						{
							text10 = text10 + " " + GameStrings.Get("GLOBAL_KEYWORD_SHIFTING_ADDS_STEALTH_TEXT");
						}
						if (tag8 == 102564)
						{
							text10 = text10 + " " + GameStrings.Get("GLOBAL_KEYWORD_SHIFTING_ADDS_SPELL_DAMAGE_TEXT");
						}
```

SHIFTING 关键词的 tooltip 渲染：读取 TRANSFORMED_FROM_CARD 获取变形源实体 → 根据源卡牌 ID 决定是否附加特殊文本（如潜行、法术伤害）。

### ZoneMgr.cs — zone 变更冲突检测（行：1805）

```csharp
				global::Entity entity2 = zoneChange2.GetEntity();
				if (entity == entity2)
				{
					if (flag)
					{
						TAG_ZONE destinationZoneTag2 = zoneChange2.GetDestinationZoneTag();
						if (destinationZoneTag != destinationZoneTag2)
						{
							goto IL_12E;
						}
						if (destinationZoneTag == TAG_ZONE.PLAY && entity.HasTag(GAME_TAG.TRANSFORMED_FROM_CARD) && entity.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD) != entity.GetTag(GAME_TAG.DATABASE_ID))
						{
							int tag = entity.GetTag(GAME_TAG.LAST_AFFECTED_BY);
							global::Entity entity3 = GameState.Get().GetEntity(tag);
							if (entity3 != null && GameUtils.TranslateCardIdToDbId(entity3.GetCardId(), false) == 61187)
							{
								goto IL_12E;
							}
						}
					}
					ZoneChange zoneChange3 = this.FindNextDstPosChange(serverChangeList, i, entity2);
```

zone 变更合并逻辑中的特殊处理：当实体进入 PLAY zone、有 TRANSFORMED_FROM_CARD 且该值不等于 DATABASE_ID 时，检查 LAST_AFFECTED_BY 是否指向特定实体（DBID 61187）。用于处理变形实体 zone 位置的预测冲突。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SHIFTING | 438 | TooltipPanelManager 中 SHIFTING 关键词渲染时读取 TRANSFORMED_FROM_CARD 获取源实体 |
| SHIFTING_MINION | 549 | 同上——SHIFTING 子类型，渲染时读取此 tag 查找变形源 |
| SHIFTING_WEAPON | 550 | 同上——SHIFTING 子类型 |
| SHIFTING_SPELL | 936 | 同上——SHIFTING 子类型 |
| SHIFTING_TOP | 3894 | 同上——SHIFTING 子类型 |
| DATABASE_ID | 327 | ZoneMgr 中将 TRANSFORMED_FROM_CARD 与 DATABASE_ID 比较以判断卡牌是否发生了变形 |
| LAST_AFFECTED_BY | 18 | ZoneMgr 冲突检测链中使用——当变形实体进入 PLAY zone 时检查 LAST_AFFECTED_BY 指向的来源实体 |

## 值语义

**类型**：引用（值为卡牌 DBID）

| 值 | 含义 |
|----|------|
| 0 | 未变形（默认值，卡牌未被变形效果替换过） |
| N (N > 0) | 变形前源卡牌的 DBID（如 94727 对应某张变色龙相关卡牌） |

写入方未在客户端代码中——推测由服务端 power 脚本在变形时写入源卡牌 DBID。dbf 中 20 条 CARD_TAG 记录（isReferenceTag=0）为静态预设值——这些卡牌在 dbf 层面已配置了变形来源，说明变形关系在数据层是确定的。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 20 | 所有记录 isReferenceTag=0，值全为 DBID 引用（94727, 95408, 95454, 95464, 95856）——这些是变形后的卡牌，其 tag 值在 dbf 中预设为源卡牌 DBID |
