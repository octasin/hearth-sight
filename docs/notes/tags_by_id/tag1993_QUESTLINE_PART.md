# QUESTLINE_PART (1993)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 files, 2 call sites
> **🔵 客户端可验证**（GetTag、HasTag 存在）
> `_query_dbf_tag.py` → 33 records (CARD_TAG.json) | `_query_card_tag.py` → 33 cards

## 机制

此 tag 标识任务线（Questline）卡牌的当前阶段编号（1、2 或 3）。从名称和结构推断：每个任务线卡牌有三个阶段，阶段 1 和 2 各有一个任务要求，阶段 3 是最终奖励。此 tag 记录玩家当前推进到了哪个阶段。

客户端的消费方在 `QuestlineProgressUI` 中，有两个调用点：

1. **UI 文本更新**（`UpdateQuestDetailText()`）：读取此 tag 的值，根据阶段编号显示对应的本地化文本（"GAMEPLAY_QUESTLINE_PART_1/2/3"），并切换对应阶段的视觉特效（part1 FX、part2 FX、final FX）。

2. **奖励可见性控制**：当此 tag 的值 < 3（即处于阶段 1 或 2，尚未到达最终奖励）时，奖励卡 actor 以 GHOSTMODE（幽灵模式/半透明效果）显示，表示该奖励尚不可用。

值由 dbf 静态配置初始值（1/2/3 各 11 条，对应每个任务线卡牌的三个不同阶段）。写入方未在客户端代码中——推测由服务端在对局中更新（玩家每完成一个阶段的要求后推进）。

## 代码引用

### QuestlineProgressUI.cs — `UpdateQuestDetailText()`（行：67-81）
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
		this.m_QuestDetailTextLeft.gameObject.SetActive(false);
		this.m_QuestDetailTextRight.gameObject.SetActive(false);
	}
```
读取 `QUESTLINE_PART` 的值，根据 1/2/3 显示对应的阶段文本和视觉特效。左侧文本显示当前阶段，右侧文本显示下一阶段。

### QuestlineProgressUI.cs — 奖励可见性检查（行：282-285）
```csharp
		if (entity.HasTag(GAME_TAG.QUESTLINE) && entity.GetTag(GAME_TAG.QUESTLINE_PART) < 3)
		{
			this.m_questRewardActor.ActivateSpellBirthState(SpellType.GHOSTMODE);
		}
```
当任务线尚未到达最终阶段（part < 3）时，将奖励卡以幽灵模式（半透明）显示，表示尚未解锁。

### GAME_TAG.cs — 枚举定义（行：627）
```csharp
	QUESTLINE_PART,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUESTLINE | 1987 | 前置检查——HasTag(QUESTLINE) 为 true 时才读取此 tag |
| QUESTLINE_REQUIREMENT_MET_1 | 1994 | 同系统——当前阶段第 1 个要求是否完成 |
| QUESTLINE_REQUIREMENT_MET_2 | 1995 | 同系统——当前阶段第 2 个要求是否完成 |
| QUESTLINE_REQUIREMENT_MET_3 | 1996 | 同系统——当前阶段第 3 个要求是否完成 |
| QUESTLINE_FINAL_REWARD_DATABASE_ID | 1992 | 同系统——最终奖励卡的 DBID |

## 值语义

**类型**：枚举（1/2/3）

| 值 | 含义 |
|----|------|
| 1 | 任务线第一阶段 |
| 2 | 任务线第二阶段 |
| 3 | 任务线第三阶段（最终阶段，可领取最终奖励） |

dbf 数据中，33 条记录均分三组：11 张卡值为 1，11 张卡值为 2，11 张卡值为 3——对应每个任务线卡牌的三个不同阶段。值在对局中由服务端更新（玩家完成阶段要求后推进），dbf 中是初始静态配置。

## dbf

33 条 CARD_TAG 记录，值 1/2/3 各 11 条。无 `isReferenceTag` 或 `isPowerKeywordTag` 标记。
