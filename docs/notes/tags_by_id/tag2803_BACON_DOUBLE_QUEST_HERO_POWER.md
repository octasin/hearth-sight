# BACON_DOUBLE_QUEST_HERO_POWER (2803)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 1 record (CARD_TAG.json) | `_query_card_tag.py` → 1 card
>
> 🔵 客户端可验证（HasTag 存在）

## 机制

BACON_DOUBLE_QUEST_HERO_POWER 标记酒馆战棋中拥有"双任务英雄技能"的英雄。这是一个 UI 控制 tag——影响英雄技能 actor 的显示/隐藏逻辑。

客户端唯一消费点在 `PlayerLeaderboardPlayerOverlay.UpdateHeroPower()` 中。当英雄实体有此 tag 时，通过 `HasTag` 检查触发副作用（`GetEntity()` 的延迟加载），但不直接影响 heroPowerActor 的显示逻辑（显示/隐藏由 flag/flag2 变量控制）。然而，即使 GetTag 值本身未被赋值使用，此 HasTag 调用仍在 heroPowerActor 显示判断之前执行——推测触发实体状态的延迟初始化。

与 `BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED` (2716) 在同一方法中消费，共同控制英雄技能 UI。

dbf 仅 1 条 CARD_TAG 记录（cardId=92961, 值=1），推测为静态标记。写入方推测在服务端。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — UpdateHeroPower（行: 178-193）

```csharp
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
```

`HasTag(BACON_DOUBLE_QUEST_HERO_POWER)` 结果未被赋值使用——推测为触发 heroPowerActor 的延迟初始化。tag 的存在与否不影响 actor 的显示/隐藏（由 flag/flag2 控制），但此调用在显示判断之前执行。

### GAME_TAG.cs — 枚举定义（行: 1771）

```csharp
		BACON_DOUBLE_QUEST_HERO_POWER = 2803,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | cardId=92961, 值=1（布尔语义），isReferenceTag: 0 |

仅 1 条 CARD_TAG 记录，全量来自 CARD_TAG。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID | 2714 | UpdateHeroPower 中同路径的 GetTag——决定 heroPowerActor 显示/隐藏 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED | 2716 | 同方法中紧邻的 GetTag——消费在同一 UI 更新方法中 |

## 值语义

**类型**：布尔（从 `HasTag` 存在性判断推断）

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 无双任务英雄技能 |
| 1 或存在此 tag | 英雄拥有双任务英雄技能——推测触发 Actor 初始化副作用 |

写入方推测在服务端。
