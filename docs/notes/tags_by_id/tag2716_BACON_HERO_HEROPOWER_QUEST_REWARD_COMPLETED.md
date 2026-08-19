# BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED (2716)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED 标记酒馆战棋中英雄技能的"任务奖励"是否已完成。这是一个 UI 状态 tag，纯运行时由服务端在对局中当英雄技能任务奖励完成时设置，客户端只读。

客户端在两处消费此 tag：

1. **Entity.cs — tag 变更路由**：在实体的 tag 变更大 switch 中，此 tag 被列为需要进入玩家计分板更新的路由分支。当 tag 值变更时，触发 `PlayerLeaderboardManager.UpdatePlayerTileHeroPower` 更新英雄技能图标。

2. **PlayerLeaderboardPlayerOverlay.cs** — 两处消费：
   - `UpdateHeroPower()`：读取此 tag（`GetTag` 结果未赋值，推测触发副作用或验证存在性），与 `BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID`（2714）一起控制英雄技能 UI actor 的显示/隐藏。
   - `UpdateBGQuestRewards()`：通过 `GetTag != 0` 判断是否完成，控制完成视觉特效（BGRewardVFX）的激活状态。

dbf 无记录——纯运行时 tag。写入方推测在服务端，客户端只读。

## 代码引用

### Entity.cs — tag 变更路由（行: 1042）

```csharp
			if (tag <= GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED)
			{
				if (tag != GAME_TAG.BACON_HERO_BUDDY_PROGRESS)
				{
					if (tag != GAME_TAG.IMMOLATESTAGE)
					{
						if (tag - GAME_TAG.BACON_HERO_QUEST_REWARD_DATABASE_ID > 3)
						{
							return;
						}
						PlayerLeaderboardManager playerLeaderboardManager2 = PlayerLeaderboardManager.Get();
						if (playerLeaderboardManager2 != null)
						{
							playerLeaderboardManager2.UpdatePlayerTileHeroPower(this, change.newValue);
						}
					}
				}
			}
```

此路由分支覆盖了从 BACON_HERO_QUEST_REWARD_DATABASE_ID (2713) 到 BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED (2716) 的 tag 范围，排除 BUDDY_PROGRESS (2364) 和 IMMOLATESTAGE (2600)，仅处理 ID 差值 ≤3 的 tag 变更，触发英雄技能图标刷新。

### PlayerLeaderboardPlayerOverlay.cs — UpdateHeroPower（行: 172-193）

```csharp
		private void UpdateHeroPower()
		{
			if (this.m_heroPowerActor == null)
			{
				return;
			}
			bool flag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID) != 0;
			this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED);
			bool flag2 = this.m_trinketActorHeroPower != null;
			if (this.m_heroPowerActor.GetEntity() != null)
			{
				this.m_heroPowerActor.GetEntity().HasTag(GAME_TAG.BACON_DOUBLE_QUEST_HERO_POWER);
			}
			if (!flag2 && !flag)
			{
				this.m_heroPowerActor.gameObject.SetActive(true);
				this.m_heroPowerActor.Show();
				return;
			}
			this.m_heroPowerActor.Hide();
			this.m_heroPowerActor.gameObject.SetActive(false);
		}
```

`GetTag` 结果未赋值给变量——推测此行触发 tag 读取副作用或验证存在性。主要逻辑：当有数据库 ID 或 trinket 时隐藏英雄技能 actor，否则显示。

### PlayerLeaderboardPlayerOverlay.cs — UpdateBGQuestRewards（行: 206-228）

```csharp
		private bool UpdateBGQuestRewards()
		{
			if (GameState.Get() == null)
			{
				return false;
			}
			if (this.HeroEntity == null)
			{
				Debug.LogWarning("UpdateBGQuestRewards - Player Hero Entity is null");
				return false;
			}
			bool active = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID) != 0;
			bool flag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED) != 0;
			bool active2 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_DATABASE_ID) != 0 && GameState.Get().BattlegroundsAllowQuests();
			bool flag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_COMPLETED) != 0;
			if (this.m_heroPowerQuestRewardActor != null)
			{
				this.m_heroPowerQuestRewardActor.gameObject.SetActive(active);
				this.m_heroPowerQuestRewardActor.Show();
```

`flag`（即此 tag != 0 的结果）用于后续控制 BGRewardVFX 完成特效的激活状态。

### GAME_TAG.cs — 枚举定义（行: 1769）

```csharp
		BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED,
```

## dbf 数据

无 dbf 记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID | 2714 | 同一代码路径中的配对 tag——database ID 指示奖励是什么，COMPLETED 标记是否已完成 |
| BACON_HERO_QUEST_REWARD_DATABASE_ID | 2713 | Entity.cs 路由分支的起始 tag，同在 UpdateBGQuestRewards 中读取 |
| BACON_HERO_QUEST_REWARD_COMPLETED | 2715 | UpdateBGQuestRewards 中普通（非英雄技能）任务奖励的完成标记，与 2716 配对读取 |
| BACON_HERO_BUDDY_PROGRESS | 2364 | Entity.cs 路由中明确排除的 tag |
| IMMOLATESTAGE | 2600 | Entity.cs 路由中明确排除的 tag |
| BACON_DOUBLE_QUEST_HERO_POWER | 2803 | UpdateHeroPower 中同路径的 HasTag 检查 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 英雄技能任务奖励未完成 |
| 1（非 0） | 英雄技能任务奖励已完成 |

写入方推测在服务端（对局中任务完成时动态设置），客户端只读。
