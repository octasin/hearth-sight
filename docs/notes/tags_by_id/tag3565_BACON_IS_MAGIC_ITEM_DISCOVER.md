# BACON_IS_MAGIC_ITEM_DISCOVER (3565)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 5 call sites
> `_query_dbf_tag.py` → 10 records (CARD_TAG.json) | `_query_card_tag.py` → 10 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

此 tag 标记酒馆战棋中的"魔法物品发现"（Magic Item / Trinket Discover）类型的发现来源实体。在酒馆战棋中，魔法物品（饰品/Trinket）是通过发现机制获得的特殊能力卡牌，与普通的战棋发现（Discover）在 UI 展示上有区别。

客户端通过此 tag 在多个位置区分魔法物品发现和普通发现：

- **选择特效**：`ChoiceCardMgr` 在初始化选择任务时，为魔法物品发现加载专用的 `TrinketChoiceEffectData`（饰品选择特效数据），而非默认的发现特效
- **卡片动画**：魔法物品发现的选择卡片显示/隐藏时间设为 0（即时显示），而普通发现有 0.2 秒的过渡动画
- **自动选择行为**：在 `InputManager` 中，如果是单选（IsSingleChoice）且来源实体有魔法物品发现 tag，则不会自动发送选择——需要玩家手动点击确认

### 值的来源

dbf 静态配置（`CARD_TAG` 表，10 条记录，全部值为 1）。写入方为数据配置。

### 生命周期

对局中不变。此 tag 在实体创建时从 dbf 加载，对局期间只读。

## 代码引用

### ChoiceCardMgr.cs — 选择特效数据加载（行：45）
```csharp
if (tag != GAME_TAG.USE_DISCOVER_VISUALS)
{
	if (tag != GAME_TAG.GOOD_OL_GENERIC_FRIENDLY_DRAGON_DISCOVER_VISUALS)
	{
		if (tag == GAME_TAG.BACON_IS_MAGIC_ITEM_DISCOVER)
		{
			if (tagSpecificChoiceEffect.m_ValueSpellMap.Count > 0)
			{
				this.m_TrinketChoiceEffectData = tagSpecificChoiceEffect.m_ValueSpellMap[0].m_ChoiceEffectData;
			}
		}
	}
}
```

`ChoiceEffectData` 初始化（行 45）：在遍历 tag 对应的选择特效配置时，当匹配到此 tag，加载 `TrinketChoiceEffectData`——饰品专用的发现 UI 特效数据。

### ChoiceCardMgr.cs — 选择任务初始化（行：716）
```csharp
Entity entity = GameState.Get().GetEntity(choices.Source);
if (entity != null)
{
	state.m_showFromDeck = entity.HasTag(GAME_TAG.SHOW_DISCOVER_FROM_DECK);
	state.m_isMagicItemDiscover = entity.HasTag(GAME_TAG.BACON_IS_MAGIC_ITEM_DISCOVER);
	state.m_isShopChoice = entity.HasTag(GAME_TAG.IS_SHOP_CHOICE);
}
if (state.m_isMagicItemDiscover)
{
	this.m_ChoiceData.m_CardHideTime = 0f;
	this.m_ChoiceData.m_CardShowTime = 0f;
}
```

发现选择状态初始化（行 716-722）：判断来源实体是否携带此 tag。若是，将卡片显示/隐藏时间设为 0（即无动画过渡，卡片即时出现）。

### ChoiceCardMgr.cs — 获取选择特效数据（行：1657）
```csharp
if (sourceCard.GetEntity().HasTag(GAME_TAG.BACON_IS_MAGIC_ITEM_DISCOVER))
{
	return this.m_TrinketChoiceEffectData;
}
```

在特效数据获取方法中（行 1657），此 tag 的判断排在一系列 tag 检查之后（ADAPT→GEARS→DRAGON→MAGIC_ITEM），返回对应的饰品选择特效。

### ChoiceCardMgr.cs — 子选项选择（行：2412）
```csharp
choiceState.m_isMagicItemDiscover = entity.HasTag(GAME_TAG.BACON_IS_MAGIC_ITEM_DISCOVER);
choiceState.m_isLaunchpadAbility = entity.HasTag(GAME_TAG.LAUNCHPAD);
```

子选项选择状态初始化（行 2412）：标记子选项来源是否为魔法物品发现。与 `m_isTitanAbility` 和 `m_isLaunchpadAbility` 并列设置，共同影响子选项 UI 布局。

### InputManager.cs — 自动选择禁止（行：3924）
```csharp
if (friendlyEntityChoices.IsSingleChoice() && ... && (entity2 == null || !entity2.HasTag(GAME_TAG.BACON_IS_MAGIC_ITEM_DISCOVER)))
{
	this.m_gameState.SendChoices();
}
```

输入处理（行 3924）：单选情况下，如果来源实体携带此 tag，客户端不会自动发送选择指令——需要玩家手动确认饰品选择（防止误操作）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| USE_DISCOVER_VISUALS | 1342 | 同一特效配置遍历中并列判断的 tag——普通发现视觉效果 |
| GOOD_OL_GENERIC_FRIENDLY_DRAGON_DISCOVER_VISUALS | 1364 | 同一遍历链中的 tag——龙类发现视觉效果 |
| SHOW_DISCOVER_FROM_DECK | 1816 | 同一切换 state 初始化中并列设置的标记 |
| IS_SHOP_CHOICE | 4480 | 同一 state 初始化中并列设置的标记 |
| GEARS | 1052 | 同一 `GetChoiceEffectData` 方法链中优先判断的 tag |
| LAUNCHPAD | 3563 | 同一切换 state 初始化（行 2412-2413）中并列设置的标记 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1（HasTag 为 true） | 此实体为魔法物品发现来源——使用饰品专用 UI 特效和交互逻辑 |
| 0 或未设置（HasTag 为 false） | 普通实体（常规发现或其他类型） |

dbf 中 10 条记录全部为值 1。
