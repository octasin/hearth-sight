# QUESTLINE (1725)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 3 files, 5 call sites
> `_query_dbf_tag.py` → 34 records (CARD_TAG 33 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 33 cards

## 机制

QUESTLINE 是一个关键词 tag，标记"任务线"（Questline）卡牌。任务线是任务（Quest）的变体——分三个步骤逐步完成，每个步骤完成后获得阶段性奖励，全部完成后获得最终奖励。

作为布尔型标记 tag（dbf 中所有 33 条记录值均为 1），它的作用是指示实体属于"任务线"这一卡牌类型。客户端代码中四个消费场景：

1. **身份判断**：`EntityBase.IsQuestline()` 和 `IsQuestOrQuestline()` 用于判断实体是否为任务线卡牌。
2. **视觉模型选择**：在奥秘区域（SECRET zone）中，`ActorNames` 根据 QUESTLINE tag 选择对应的视觉预制件——与 QUEST、SIDE_QUEST、SIGIL 等并列判断。
3. **进度 UI 渲染**：`QuestlineProgressUI` 读取 QUESTLINE_PART（子 tag）显示任务线三步骤的进度和阶段性奖励状态。

QUESTLINE 自身不存储进度——进度由 QUESTLINE_PART 子 tag 独立跟踪（值域 1-3）。任务线的触发、目标计数、奖励发放未在客户端代码中找到，推测由服务端控制——客户端仅根据 tag 驱动 UI 展示。

## 代码引用

### EntityBase.cs — `IsQuestline()`（行：610-612）

```csharp
public bool IsQuestline()
{
	return this.HasTag(GAME_TAG.QUESTLINE) && !this.IsBaconSpell();
}
```

判断实体是否为任务线卡牌。排除酒馆法术（Bacon Spell）——酒馆中的"任务线"类效果不算作标准任务线。

### EntityBase.cs — `IsQuestOrQuestline()`（行：616-619）

```csharp
public bool IsQuestOrQuestline()
{
	return !this.IsBaconSpell() && (this.HasTag(GAME_TAG.QUEST) || this.HasTag(GAME_TAG.QUESTLINE));
}
```

组合判断——实体是否为任务或任务线。两者在多个逻辑路径中需要一起处理（共享奥秘区域的展示逻辑）。

### ActorNames.cs — 奥秘区域视觉模型选择（行：127-131）

```csharp
bool flag2 = entityBase.HasTag(GAME_TAG.QUEST);
bool flag3 = entityBase.HasTag(GAME_TAG.SIDE_QUEST);
bool flag4 = entityBase.HasTag(GAME_TAG.QUESTLINE);
bool flag5 = entityBase.HasTag(GAME_TAG.SIGIL);
bool flag6 = entityBase.HasTag(GAME_TAG.OBJECTIVE);
```

在 SECRET 区域中，根据实体的关键词 tag 选择对应的视觉预制件模型。QUESTLINE 与 QUEST、SIDE_QUEST 等共同构成奥秘区域的展示判断链。

### QuestlineProgressUI.cs — `UpdateQuestDetailText()`（行：65-81）

```csharp
private void UpdateQuestDetailText()
{
	Entity entity = this.m_originalQuestActor.GetEntity();
	if (entity.HasTag(GAME_TAG.QUESTLINE))
	{
		int tag = entity.GetTag(GAME_TAG.QUESTLINE_PART);
		if (tag >= 1 && tag <= 3)
		{
			this.m_QuestDetailTextLeft.Text = GameStrings.Get("GAMEPLAY_QUESTLINE_PART_" + tag.ToString());
			this.m_QuestDetailTextRight.Text = GameStrings.Get("GAMEPLAY_QUESTLINE_PART_" + (tag + 1).ToString());
			this.m_QuestDetailTextLeft.gameObject.SetActive(true);
			this.m_QuestDetailTextRight.gameObject.SetActive(true);
			this.m_QuestlinePart1FXReference.SetActive(tag == 1);
			this.m_QuestlinePart2FXReference.SetActive(tag == 2);
			this.m_QuestlineFinalFXReference.SetActive(tag == 3);
			return;
		}
	}
```

任务线进度面板的核心渲染逻辑：读取 QUESTLINE_PART（当前进度在第几步），根据值 1-3 显示步骤进度文本和对应的视觉特效（完成标记、箭头等）。

### QuestlineProgressUI.cs — 奖励幽灵模式（行：282-285）

```csharp
if (entity.HasTag(GAME_TAG.QUESTLINE) && entity.GetTag(GAME_TAG.QUESTLINE_PART) < 3)
{
	this.m_questRewardActor.ActivateSpellBirthState(SpellType.GHOSTMODE);
}
```

如果任务线尚未完成全部三步（QUESTLINE_PART < 3），阶段性奖励演员以"幽灵模式"（半透明）显示——视觉上表示奖励尚未解锁。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUESTLINE_PART | 1726 | QUESTLINE 的进度子 tag——当前完成到第几步（1-3） |
| QUEST | 462 | 同族关键词——普通任务，一起在 SECRET 区域展示和身份判断中使用 |
| SIDE_QUEST | 1192 | 同族关键词——支线任务 |
| SIGIL | 1749 | 同族关键词——符咒，同在 SECRET 区域展示 |
| OBJECTIVE | 2311 | 同族关键词——目标 |
| PUZZLE | 979 | 同族关键词——谜题 |

## 值语义

**类型**：布尔（关键词标记）

| 值 | 含义 |
|----|------|
| 1 | 此卡牌为任务线（Questline）关键词 |
| 0 或未设置 | 非任务线 |

dbf 中 33 条记录全部为值 1。所有记录均标注 `isPowerKeywordTag: true`，表示这是作为关键词在卡牌模板文本中展示的 tag。KEYWORD_TEXT.json 中有 1 条关键词定义（GLOBAL_KEYWORD_QUESTLINE），含中英文名称和工具提示文本。
