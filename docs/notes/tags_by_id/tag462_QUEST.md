# QUEST (462)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 4 call sites | 🔵 客户端可验证
> `_query_dbf_tag.py` → 70 records (CARD_TAG 69 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 69 cards

## 机制

QUEST 是炉石的任务关键词机制——从"勇闯安戈洛"引入，打出后挂在英雄头像旁，完成条件后获得奖励（通常是强力随从或效果）。此 tag 为布尔型标记，值为 1 表示该卡牌是任务牌。

客户端中的消费代码全部为分类/视觉目的：

1. **ActorNames.cs**：决定奥秘区（SECRET zone）中卡牌的 actor 资源名——任务牌在奥秘区使用特殊的视觉 asset，与支线任务（SIDE_QUEST）、任务线（QUESTLINE）、印记（SIGIL）、目标（OBJECTIVE）、谜题（PUZZLE）、规则书（RULEBOOK）等不同。

2. **EntityBase.cs**：`IsQuest()` 和 `IsQuestOrQuestline()` 方法——实体的分类判断，用于后续逻辑分支（如卡牌文本构建、UI 交互限制）。

3. **TooltipPanelManager.cs**：在酒馆战棋（Battlegrounds）中，任务关键词渲染为 BACON_QUEST_TOOLTIP 而非标准 QUEST tooltip。

值来源于 dbf 静态配置——69 张卡牌的 CARD_TAG 中 QUEST=1。isPowerKeywordTag=59，说明此 tag 在 power 系统中被标记为关键词以驱动卡牌文本生成。

## 代码引用

### ActorNames.cs — 奥秘区 actor 选择（行：127）

```csharp
	case TAG_ZONE.SECRET:
	{
		bool flag2 = entityBase.HasTag(GAME_TAG.QUEST);
		bool flag3 = entityBase.HasTag(GAME_TAG.SIDE_QUEST);
		bool flag4 = entityBase.HasTag(GAME_TAG.QUESTLINE);
		bool flag5 = entityBase.HasTag(GAME_TAG.SIGIL);
		bool flag6 = entityBase.HasTag(GAME_TAG.OBJECTIVE);
		bool flag7 = entityBase.HasTag(GAME_TAG.PUZZLE);
		TAG_PUZZLE_TYPE puzzleType = entityBase.GetPuzzleType();
		bool flag8 = entityBase.HasTag(GAME_TAG.RULEBOOK);
		if (entityBase != null && entityBase.IsBobQuest())
```

在 SECRET zone（奥秘区）中，根据 tag 标志选择正确的 actor prefab——任务、支线任务、任务线、印记、目标、谜题、规则书各自有不同的视觉资源。QUEST 是其中的一个判断条件，决定使用任务牌的专属 actor。

### EntityBase.cs — `IsQuest()`（行：606）

```csharp
// Token: 0x0601308D RID: 77965 RVA: 0x0011B2CE File Offset: 0x001194CE
public bool IsQuest()
{
	return this.HasTag(GAME_TAG.QUEST) && !this.IsBaconSpell();
}
```

`IsQuest()` 方法：判断实体是否为任务牌（排除酒馆战棋法术）。这是实体分类的便捷方法，被代码中其他位置调用以区分任务牌与非任务牌的行为。

### EntityBase.cs — `IsQuestOrQuestline()`（行：618）

```csharp
// Token: 0x0601308F RID: 77967 RVA: 0x0011B302 File Offset: 0x00119502
public bool IsQuestOrQuestline()
{
	return !this.IsBaconSpell() && (this.HasTag(GAME_TAG.QUEST) || this.HasTag(GAME_TAG.QUESTLINE));
}
```

`IsQuestOrQuestline()` 方法：判断实体是否为任务或任务线（两者都是挂在头像旁、完成条件后获得奖励的机制）。组合使用 QUEST 和 QUESTLINE tag。

### TooltipPanelManager.cs — 酒馆战棋关键词提示（行：1957）

```csharp
				if (tag == GAME_TAG.QUEST)
				{
					this.SetupKeywordPanel(GAME_TAG.BACON_QUEST_TOOLTIP);
					return true;
				}
				if (tag == GAME_TAG.REBORN)
				{
					this.SetupKeywordPanel(GAME_TAG.BACON_REBORN_TOOLTIP);
					return true;
				}
```

在酒馆战棋模式下，QUEST 关键词的 tooltip 渲染被重定向为 BACON_QUEST_TOOLTIP——使用酒馆战棋专用的关键词面板和文本，而非标准模式的 QUEST 关键词。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SIDE_QUEST | 1192 | ActorNames 中同组判断——奥秘区 actor 选择中并列检查的 tag |
| QUESTLINE | 1725 | EntityBase.IsQuestOrQuestline() 中组合使用——任务线是任务机制的变体 |
| SIGIL | 1749 | ActorNames 中同组判断——奥秘区中印记与任务并列检查 |
| OBJECTIVE | 2311 | ActorNames 中同组判断——目标与任务并列检查 |
| PUZZLE | 979 | ActorNames 中同组判断——谜题与任务并列检查 |
| RULEBOOK | 1430 | ActorNames 中同组判断——规则书与任务并列检查 |
| BACON_QUEST_TOOLTIP | 2705 | TooltipPanelManager 中 QUEST 在酒馆战棋模式下代理到 BACON_QUEST_TOOLTIP |
| BACON_IS_BOB_QUEST | 2732 | EntityBase.IsBobQuest() 区分酒馆任务——IsQuest() 通过排除 IsBaconSpell() 来分离标准任务和酒馆任务 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非任务牌（默认） |
| 1 | 任务牌——打出后挂在头像旁，完成条件后获得奖励 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 69 | 所有记录 tagValue=1；isReferenceTag=9，isPowerKeywordTag=59（power 系统中用于关键词文本生成） |
| KEYWORD_TEXT | 1 | m_ID=31, m_name=GLOBAL_KEYWORD_QUEST, m_noteDesc="Quest"，用于卡牌文本中的任务关键词显示 |
