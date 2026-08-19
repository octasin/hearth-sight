# MERCENARIES_DISCOVER_SOURCE (2752)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（HasTag 存在）

## 机制

MERCENARIES_DISCOVER_SOURCE 标记一个佣兵（Mercenaries）技能实体为"发现来源"（discover source）。这是一个**排除性标记**——拥有此 tag 的实体被排除在 tooltip 面板展示之外。

客户端唯一消费点在 `LettuceMissionEntity.GetOverwriteKeywordHelpPanelDisplay()` 中——该方法构建佣兵任务界面的关键词帮助面板。此 tag 的实体在遍历技能列表时被跳过，不生成 tooltip 数据：

1. **第一处（行 714）**：在宝藏卡牌（treasure card）的 tooltip 生成逻辑中，同时检查 `LETTUCE_IS_TREASURE_CARD` (2170) 和 `!MERCENARIES_DISCOVER_SOURCE`——只有是宝藏卡牌**且不是**发现来源的技能才生成 tooltip。

2. **第二处（行 726）**：在普通技能实体的 tooltip 生成逻辑中，排除发现来源（`!MERCENARIES_DISCOVER_SOURCE`）、排除宝藏卡牌、排除装备——仅对普通技能实体生成 tooltip。

两处共同语义：标记为发现来源的技能实体不应在任务界面展示为可选技能 tooltip，推测因为"发现"选项的展示逻辑与普通技能选项不同。

dbf 无记录——纯运行时 tag。写入方推测在服务端，客户端只读。

## 代码引用

### LettuceMissionEntity.cs — GetOverwriteKeywordHelpPanelDisplay，宝藏卡牌分支（行: 711-721）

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
```

宝藏卡牌 skill 的 tooltip 生成：仅在实体是宝藏卡牌且**不是**发现来源时才添加到 tooltip 列表。排除逻辑使用 `!HasTag(MERCENARIES_DISCOVER_SOURCE)`。

### LettuceMissionEntity.cs — GetOverwriteKeywordHelpPanelDisplay，普通技能分支（行: 723-733）

```csharp
				foreach (int id2 in entity.GetLettuceAbilityEntityIDs())
				{
					global::Entity entity3 = GameState.Get().GetEntity(id2);
					if (entity3 != null && !entity3.HasTag(GAME_TAG.MERCENARIES_DISCOVER_SOURCE) && !entity3.HasTag(GAME_TAG.LETTUCE_IS_TREASURE_CARD) && !entity3.IsLettuceEquipment())
					{
						list.Add(new TooltipPanelManager.TooltipPanelData
						{
							m_title = entity3.GetName(),
							m_description = UberText.RemoveMarkupAndCollapseWhitespaces(entity3.GetCardTextInHand(), true, true, false)
						});
					}
				}
```

普通技能实体的 tooltip 生成：排除发现来源、排除宝藏卡牌、排除装备。三个条件用 `&&` 连接，全部不满足时才添加到 tooltip 列表。

### GAME_TAG.cs — 枚举定义（行: 2109）

```csharp
		MERCENARIES_DISCOVER_SOURCE = 2752,
```

## dbf 数据

无 dbf 记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_IS_TREASURE_CARD | 2170 | 同一代码路径中的并列排除条件——两处消费都与此 tag 通过 `&&` 或 `!` 组合使用 |

## 值语义

**类型**：布尔（从 `HasTag` 存在性判断推断）

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 不是发现来源——正常参与 tooltip 展示 |
| 1 或存在此 tag | 是发现来源——在 tooltip 面板中被排除，推测使用独立的发现选择 UI |

写入方推测在服务端（对局中动态设置），客户端只读。
