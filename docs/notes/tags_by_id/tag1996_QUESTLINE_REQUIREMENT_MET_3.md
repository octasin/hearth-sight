# QUESTLINE_REQUIREMENT_MET_3 (1996)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> **🔵 客户端可验证**（HasTag 存在）
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

此 tag 是一个布尔标记，推测由服务端在对局中设置，表示任务线当前阶段的第 3 个要求是否已完成（从名称和 UI 行为推断）。客户端不写入此 tag，仅读取它以控制 UI 显示。

消费方在 `QuestlineProgressUI.UpdateQuestRequirementText()` 中：当 UI 更新任务要求文本和进度时，通过 `HasTag(QUESTLINE_REQUIREMENT_MET_3)` 检查该要求是否完成，已完成则显示对勾图标（checkmark），未完成则隐藏。

此 tag 无 dbf 记录，是纯运行时 tag——推测值在对局开始时由服务端根据玩家进度下发，并在玩家完成要求时由服务端更新。写入方未在客户端代码中。

## 代码引用

### QuestlineProgressUI.cs — `UpdateQuestRequirementText()`（行：133）
```csharp
		this.m_RequirementCheckmark1.SetActive(entity.HasTag(GAME_TAG.QUESTLINE_REQUIREMENT_MET_1));
		this.m_RequirementCheckmark2.SetActive(entity.HasTag(GAME_TAG.QUESTLINE_REQUIREMENT_MET_2));
		this.m_RequirementCheckmark3.SetActive(entity.HasTag(GAME_TAG.QUESTLINE_REQUIREMENT_MET_3));
```
三个对勾图标分别由对应的 `QUESTLINE_REQUIREMENT_MET_*` tag 控制显示。只需检查 tag 存在性（HasTag），不读取具体值。

### GAME_TAG.cs — 枚举定义（行：633）
```csharp
	QUESTLINE_REQUIREMENT_MET_3,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUESTLINE | 1987 | 所属系统——任务线标记 |
| QUESTLINE_PART | 1993 | 同系统——标识当前哪个阶段，该阶段的检查项对应此 tag |
| QUESTLINE_REQUIREMENT_MET_1 | 1994 | 同系统——第 1 个要求的完成标记 |
| QUESTLINE_REQUIREMENT_MET_2 | 1995 | 同系统——第 2 个要求的完成标记 |

## 值语义

**类型**：布尔（存在性检查）

客户端仅通过 `HasTag()` 检查此 tag 是否存在，不读值。从代码模式推断：tag 存在表示要求已完成（显示对勾），tag 不存在表示未完成（隐藏对勾）。具体的整数值（如 0/1）客户端未暴露，推测由服务端控制。
