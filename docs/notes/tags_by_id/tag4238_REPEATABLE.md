# REPEATABLE (4238)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards
> 🔵 客户端可验证

## 机制

REPEATABLE 标记一张任务（Quest）卡牌是否可以重复完成。当任务带有此 tag 时，每次达到进度上限后进度条不会停止，而是回到 0 重新计数，允许玩家反复完成该任务来获取多次奖励。

客户端在两处检查此 tag：

- **进度更新动画**：`QuestController.UpdateQuestProgress()` 协程中，如果当前进度已经超过目标进度（通常发生在完成任务后进度被重置时），且 REPEATABLE 为 true，则进度文本会取模回绕（`(current + 1) % total`），而不是停在最大值不动。这使可重复任务的进度条能以循环动画回到起点。
- **进度 UI 箭头**：`QuestProgressUI.UpdateArrow()` 中，检查任务实体是否有此 tag。可重复任务显示 `m_Repeateable_Arrow`（循环箭头），不可重复任务显示 `m_Standard_Arrow`（普通箭头），以此在 UI 中视觉区分两种任务类型。

### 值的来源

dbf 静态配置——卡牌在 CARD_TAG 中携带 `tagValue=1`。客户端仅通过 `HasTag` 读取存在性（布尔语义）。

### 生命周期

卡牌实例创建时从 dbf 静态配置加载，对局中不变化。读取方仅为两个 UI 组件（QuestController、QuestProgressUI），写入方未出现在客户端代码中——由服务端/dbf 静态设定。

## 代码引用

### QuestController.cs — `UpdateQuestProgress()`（行：147-181）

```csharp
private IEnumerator UpdateQuestProgress()
{
	bool done = false;
	while (!done)
	{
		yield return new WaitForSeconds(this.m_ProgressUpdateDelay);
		bool flag = false;
		if (this.m_actor != null && this.m_actor.GetEntity() != null)
		{
			flag = this.m_actor.GetEntity().HasTag(GAME_TAG.REPEATABLE);
		}
		if (this.m_currentQuestProgress < this.m_targetQuestProgress)
		{
			if (this.m_FullTextProgressOnUpdate)
			{
				this.UpdateProgressText(this.m_targetQuestProgress);
			}
			else
			{
				this.UpdateProgressText(this.m_currentQuestProgress + 1);
			}
		}
		else if (flag && this.m_currentQuestProgress > this.m_targetQuestProgress)
		{
			this.UpdateProgressText((this.m_currentQuestProgress + 1) % this.m_questProgressTotal);
		}
		else
		{
			done = true;
		}
	}
	this.m_isScalingDown = true;
	this.m_spell.GetComponent<PlayMakerFSM>().SendEvent("ScaleDown");
	yield break;
}
```

进度更新协程的循环体中检查 REPEATABLE tag。当 `flag` 为 true 且当前进度超过目标进度时（`m_currentQuestProgress > m_targetQuestProgress`），进度文本使用 `(current + 1) % total` 取模回绕，使可重复任务的进度条能够从进度上限循环回到 0。不可重复任务（flag 为 false）在进度达到上限后直接结束（`done = true`）。

### QuestProgressUI.cs — `UpdateArrow()`（行：247-294）

```csharp
private void UpdateArrow()
{
	if (!(this.m_Battlegrounds_Arrow != null) || GameMgr.Get() == null || !GameMgr.Get().IsBattlegrounds())
	{
		bool flag = false;
		bool flag2 = false;
		if (this.m_originalQuestActor != null && this.m_originalQuestActor.GetEntity() != null)
		{
			flag = this.m_originalQuestActor.GetEntity().HasTag(GAME_TAG.REPEATABLE);
			if (this.m_originalQuestActor.GetEntity().GetCardId() == "TLC_830")
			{
				flag2 = true;
			}
			if (this.m_originalQuestActor.GetEntity().GetCardId() == "TLC_229")
			{
				flag2 = true;
			}
		}
		GameObject standard_Arrow = this.m_Standard_Arrow;
		if (standard_Arrow != null)
		{
			standard_Arrow.SetActive(!flag);
		}
		GameObject repeateable_Arrow = this.m_Repeateable_Arrow;
		if (repeateable_Arrow != null)
		{
			repeateable_Arrow.SetActive(flag);
		}
		GameObject battlegrounds_Arrow = this.m_Battlegrounds_Arrow;
		if (battlegrounds_Arrow != null)
		{
			battlegrounds_Arrow.SetActive(false);
		}
		if (flag2)
		{
			GameObject standard_Arrow2 = this.m_Standard_Arrow;
			if (standard_Arrow2 != null)
			{
				standard_Arrow2.SetActive(false);
			}
			UberText progressText = this.m_ProgressText;
			if (progressText == null)
			{
				return;
			}
			progressText.gameObject.SetActive(false);
		}
		return;
	}
	// Battlegrounds 分支 ...
}
```

`UpdateArrow()` 根据 REPEATABLE tag 控制任务进度 UI 中箭头的显示状态：`flag = true` 时激活 `m_Repeateable_Arrow`（可重复箭头）并隐藏 `m_Standard_Arrow`；`flag = false` 时相反。此外，两个特定任务卡牌 `TLC_830` 和 `TLC_229` 的硬编码检查（`flag2`）会覆盖箭头逻辑，直接隐藏标准箭头和进度文本。

### GAME_TAG.cs — 枚举定义（行：523）

```csharp
REPEATABLE = 4238,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUEST_PROGRESS | 534 | 同一协程中的进度比较——REPEATABLE 的 flag 决定进度超过目标时是取模回绕还是结束循环 |
| QUEST_PROGRESS_TOTAL | 535 | 取模回绕的边界值——`m_questProgressTotal` 作为 `(current + 1) % total` 的模数 |
| QUEST | 462 | 任务系统的顶层标记——REPEATABLE 是任务卡牌上的子属性，仅在任务卡牌上有意义 |

## 值语义

**类型**：布尔（通过 `HasTag` 检测存在性）

| 值 | 含义 |
|----|------|
| 存在（HasTag = true） | 任务可重复完成——进度条支持取模回绕，UI 显示循环箭头 |
| 不存在（HasTag = false） | 任务为一次性完成——进度达到上限后结束，UI 显示普通箭头 |

## dbf

1 条 CARD_TAG 记录（cardId 117341，tagValue=1）。仅 1 张卡牌静态携带此 tag——推测为某一可重复任务卡牌。无 KEYWORD_TEXT 或其他 dbf 表记录。无 isReferenceTag / isPowerKeywordTag 标记。
