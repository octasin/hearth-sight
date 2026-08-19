# LETTUCE_IS_TREASURE_CARD (2170)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

LETTUCE_IS_TREASURE_CARD 标记佣兵模式中的宝藏（Treasure）卡牌。在佣兵选择阶段（Action Step = LETTUCE_MERCENARY_SELECTION），客户端使用此 tag 区分宝藏卡与普通技能卡，以正确排序 tooltip 面板的展示顺序。

具体行为：遍历佣兵的所有能力实体时，优先收集带有 LETTUCE_IS_TREASURE_CARD 且非发现来源的宝藏卡 tooltip 数据，然后单独处理非宝藏卡（技能卡）的 tooltip。这样宝藏卡和技能卡在 tooltip 面板中分组展示。

写入方未在客户端代码中——推测此 tag 的值由服务端在配置佣兵能力时设置。

## 代码引用

### LettuceMissionEntity.cs — 佣兵选择阶段 tooltip (行: 714-726)

```csharp
		foreach (int id in entity.GetLettuceAbilityEntityIDs())
		{
			global::Entity entity2 = GameState.Get().GetEntity(id);
			if (entity2 != null && entity2.HasTag(GAME_TAG.LETTUCE_IS_TREASURE_CARD) && !entity2.HasTag(GAME_TAG.MERCENARIES_DISCOVER_SOURCE))
			{
				list.Add(new TooltipPanelManager.TooltipPanelData
				{
					m_title = entity2.GetName(),
					m_description = UberText.RemoveMarkupAndCollapseWhitespaces(entity2.GetCardTextInHand(), true, true, false)
				});
			}
		}
		foreach (int id2 in entity.GetLettuceAbilityEntityIDs())
		{
			global::Entity entity3 = GameState.Get().GetEntity(id2);
			if (entity3 != null && !entity3.HasTag(GAME_TAG.MERCENARIES_DISCOVER_SOURCE) && !entity3.HasTag(GAME_TAG.LETTUCE_IS_TREASURE_CARD) && !entity3.IsLettuceEquipment())
			{
```

第一个循环收集带 LETTUCE_IS_TREASURE_CARD 的实体（宝藏卡），第二个循环收集不带此 tag 且非装备的实体（普通技能卡）。两者互斥——一个实体不会同时出现在两个循环中。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MERCENARIES_DISCOVER_SOURCE | 2519 | 同一代码块中过滤——带此 tag 的实体被两个循环都排除 |
| ACTION_STEP_TYPE | 1700 | 前置条件——仅在 `LETTUCE_MERCENARY_SELECTION` 阶段执行此逻辑 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非宝藏卡——归入技能卡 tooltip 分组 |
| 非零 (1) | 宝藏卡——归入宝藏卡 tooltip 分组（优先展示） |

写入由服务端控制。推测在佣兵能力初始化时设置，对局期间不变。
