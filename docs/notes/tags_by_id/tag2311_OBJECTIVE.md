# OBJECTIVE (2311)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 81 records (CARD_TAG) | `_query_card_tag.py` → 81 cards
> 🔵 客户端可验证

## 机制

OBJECTIVE 是一个布尔 tag，标记卡牌为"目标"（Objective）类型。Objectives 是较新的任务机制变体 -- 与 QUEST、SIDE_QUEST、QUESTLINE 并列，但使用独立的视觉表现（Hero_Trigger prefab 而非 SideQuest/Sigil 的专属 prefab）。

客户端两处消费：
1. **表演 Prefab 选择**：`ActorNames` 根据卡牌类型标签（QUEST/SIDE_QUEST/QUESTLINE/SIGIL/OBJECTIVE/PUZZLE/RULEBOOK）选择对应的打出动画 prefab
2. **实体类型判断**：`EntityBase.IsObjective()` 检查 OBJECTIVE tag，返回 true 的前提条件是"有 OBJECTIVE 且非 BaconSpell"

OBJECTIVE 是 81 张卡牌共用的静态分类标签，值均为 1。

## 代码引用

### ActorNames.cs -- 类型检测和 Prefab 选择 (行: 131, 204)

```csharp
		bool flag6 = entityBase.HasTag(GAME_TAG.OBJECTIVE);
		bool flag7 = entityBase.HasTag(GAME_TAG.PUZZLE);
		// ...
		if (flag6)
		{
			if (entityBase.HasTag(GAME_TAG.OBJECTIVE_AURA))
			{
				return "Card_Play_Hero_Trigger_Aura.prefab:cf92394f0897f4443a5593d3b30be4af";
			}
			return "Card_Play_Hero_Trigger.prefab:61b3b672a79aecf46a40b7d88e2e1637";
		}
```

在 `ActorNames` 的打牌动画路径选择中，依次检查 QUEST → SIDE_QUEST → QUESTLINE → SIGIL → OBJECTIVE → PUZZLE → RULEBOOK 等类型标签。当 OBJECTIVE 为 true 时：若同时有 OBJECTIVE_AURA，使用 Hero_Trigger_Aura prefab；否则使用 Hero_Trigger prefab。

### EntityBase.cs -- `IsObjective()` (行: 636)

```csharp
	public bool IsObjective()
	{
		return this.HasTag(GAME_TAG.OBJECTIVE) && !this.IsBaconSpell();
	}
```

实体类型判断方法，返回 true 当且仅当实体有 OBJECTIVE tag 且不是酒馆法术（BaconSpell）。排除 BaconSpell 表明酒馆战棋中的"酒馆法术"机制不使用 OBJECTIVE 标签。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OBJECTIVE_AURA | 2312 | 配合使用 -- 决定使用 Hero_Trigger_Aura 还是普通 Hero_Trigger prefab |
| QUEST | 1073 | 同类型标签 -- 在 ActorNames 中同一检测链上 |
| QUESTLINE | 1725 | 同类型标签 -- 任务线，检测顺序在 SIDE_QUEST 之后 |
| SIDE_QUEST | 1192 | 同类型标签 -- 支线任务，检测顺序在 QUESTLINE 之后 |
| SIGIL | 2767 | 同类型标签 -- 符文印记，检测顺序在 SIDE_QUEST 之后 |

## 值语义

**类型**：布尔（int，仅 0/1）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非 Objective 卡牌 |
| 1 | 该卡牌为 Objective 类型 -- 使用 Hero_Trigger 打牌动画 |

81 张卡牌在 CARD_TAG 中设置了此 tag，值均为 1。其中 78 张同时有 `isPowerKeywordTag=1`。

## dbf

- **CARD_TAG**: 81 条记录（值分布：全部为 1）

tag 值在 dbf 中为静态配置，由卡牌设计时确定。
