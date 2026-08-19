# BACON_BUDDY (2154)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 3 call sites
> `_query_dbf_tag.py` → 249 records (CARD_TAG 247 + KEYWORD_TEXT 1 + SUBSET_RULE 1) | `_query_card_tag.py` → 247 cards
> 🔵 客户端可验证

## 机制

BACON_BUDDY 是一个布尔标记，指示卡牌为 Battlegrounds 伙伴（Buddy）卡。客户端消费此 tag 进行视觉效果和布局调整：

1. **幽灵模式视觉效果**：伙伴卡在 tooltip 展示（DisplayCardsInToolip）中激活 GHOSTMODE spell——推测为半透明/幽灵化的视觉状态
2. **布局缩放适配**：当展示列表中包含伙伴卡时，手机端使用更小的卡牌缩放比例（CARD_SCALE_PHONE_WITH_HERO_BUDDY）

此 tag 在 KEYWORD_TEXT 中注册为关键词 "Buddy"（GLOBAL_KEYWORD_BACON_BUDDY），并在 SUBSET_RULE 中用于卡牌子集规则。dbf 中 247 张卡牌标记了此 tag，值均为 1（布尔 true）。

## 代码引用

### DisplayCardsInToolip.cs — tooltip 创建时设置幽灵效果 (行: 130)

```csharp
		componentInChildren.UpdateAllComponents(true);
		LayerUtils.SetLayer(componentInChildren, GameLayer.Tooltip);
		if (componentInChildren.UseCoinManaGem())
		{
			componentInChildren.ActivateSpellBirthState(SpellType.COIN_MANA_GEM);
		}
		if (fullDef.EntityDef.GetTag(GAME_TAG.BACON_BUDDY) != 0)
		{
			componentInChildren.ActivateSpellBirthState(SpellType.GHOSTMODE);
		}
		componentInChildren.Hide();
```

读取 EntityDef 的 BACON_BUDDY tag——非零时激活 GHOSTMODE spell（幽灵模式视觉效果）。

### DisplayCardsInToolip.cs — 布局调整：检测是否有伙伴卡 (行: 394)

```csharp
	foreach (Actor actor in this.m_cardActors)
	{
		Entity entity = actor.GetEntity();
		EntityDef entityDef = actor.GetEntityDef();
		if ((entityDef != null && entityDef.GetTag(GAME_TAG.BACON_BUDDY) != 0) || (entity != null && entity.GetTag(GAME_TAG.BACON_BUDDY) != 0))
		{
			flag = true;
		}
	}
	float num2 = DisplayCardsInToolip.CARD_SCALE;
	if (UniversalInputManager.UsePhoneUI && flag)
	{
		num2 = DisplayCardsInToolip.CARD_SCALE_PHONE_WITH_HERO_BUDDY;
```

遍历展示列表中的卡牌，检查是否有伙伴卡。如果有，手机端使用更小的缩放比例适配。

### DisplayCardsInToolip.cs — 逐个 actor 激活幽灵效果 (行: 438)

```csharp
		if ((actor.GetEntityDef() != null && actor.GetEntityDef().GetTag(GAME_TAG.BACON_BUDDY) != 0) || (actor.GetEntity() != null && actor.GetEntity().GetTag(GAME_TAG.BACON_BUDDY) != 0))
		{
			actor.ActivateSpellBirthState(SpellType.GHOSTMODE);
		}
```

在展示列表的逐个 actor 渲染中，对伙伴卡再次激活 GHOSTMODE 视觉效果。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_COMPANION_ID | 2130 | 伙伴卡实体 ID——英雄卡通过此 tag 指向伙伴卡（被 BACON_BUDDY 标记的卡） |
| BACON_PLAYER_NUM_HERO_BUDDIES_GAINED | 2841 | 控制伙伴获取数量——与伙伴系统协同 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非伙伴卡——正常渲染 |
| 1 | 伙伴卡——激活 GHOSTMODE 视觉效果，触发 UI 布局适配 |

247 张卡牌的 CARD_TAG 记录中值均为 1。19 条记录设置了 `isReferenceTag`。

## dbf

- **CARD_TAG**: 247 条记录（值均为 1，其中 19 条 isReferenceTag）
- **KEYWORD_TEXT**: 1 条，关键词名 "Buddy"（GLOBAL_KEYWORD_BACON_BUDDY）
- **SUBSET_RULE**: 1 条（m_tagId=2154, m_minValue=1, m_maxValue=1）

tag 值在 dbf 中为静态配置（所有记录值=1），运行时由客户端读取。
