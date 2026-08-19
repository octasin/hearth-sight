# BACON_HERO_REWARD_CARD_DBID (2748)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_HERO_REWARD_CARD_DBID 存储酒馆战棋中英雄奖励卡牌的 dbf ID。这是酒馆战棋英雄奖励系统中多个并行 tag 之一，在 `PlayerLeaderboardPlayerOverlay.SetupBGQuestRewardCards()` 方法中消费。

该方法是酒馆战棋计分板中任务奖励展示的统一入口——一次性从 hero entity 读取 12 个不同的奖励相关 tag，然后调用 `InitQuestRewardActor` 初始化对应的 UI actor。BACON_HERO_REWARD_CARD_DBID 在其中的角色是：作为**普通英雄奖励卡牌**（非英雄技能奖励）的 dbf ID，传入 `InitQuestRewardActor(ref questRewardActor, ...)` 的第三个参数位置（tag5），与 `BACON_HERO_REWARD_MINION_TYPE`（2750）和 `BACON_HERO_QUEST_REWARD_DATABASE_ID`（2713）一起构成奖励展示所需的数据。

dbf 无记录——纯运行时 tag。写入方推测在服务端（对局中根据英雄选择动态设置），客户端只读。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — SetupBGQuestRewardCards（行: 1012-1030）

```csharp
			Actor heroPowerQuestRewardActor = null;
			Actor questRewardActor = null;
			int tag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID);
			int tag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_DATABASE_ID);
			int tag3 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_REWARD_MINION_TYPE);
			int tag4 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_REWARD_MINION_TYPE);
			int tag5 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_REWARD_CARD_DBID);
			int tag6 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_REWARD_CARD_DBID);
			int tag7 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_SDN1);
			int tag8 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_SDN2);
			int tag9 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_ALT_TEXT);
			int tag10 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_SDN1);
			int tag11 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2);
			int tag12 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT);
			bool result = this.InitQuestRewardActor(ref heroPowerQuestRewardActor, tag, tag4, tag6, tag10, tag11, tag12)
				& this.InitQuestRewardActor(ref questRewardActor, tag2, tag3, tag5, tag7, tag8, tag9);
			this.m_heroPowerQuestRewardActor = heroPowerQuestRewardActor;
			this.m_questRewardActor = questRewardActor;
			return result;
```

此方法是酒馆战棋英雄奖励展示的统一入口。tag5（BACON_HERO_REWARD_CARD_DBID）被传入 `InitQuestRewardActor` 用于初始化普通英雄奖励的卡牌 actor。英雄技能奖励的对应 tag（tag6, BACON_HERO_HEROPOWER_REWARD_CARD_DBID=2749）在另一条 `InitQuestRewardActor` 调用中。

### GAME_TAG.cs — 枚举定义（行: 1775）

```csharp
		BACON_HERO_REWARD_CARD_DBID = 2748,
```

## dbf 数据

无 dbf 记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_QUEST_REWARD_DATABASE_ID | 2713 | SetupBGQuestRewardCards 中并行读取的 tag——传入 questRewardActor 的 InitQuestRewardActor 调用 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID | 2714 | 同方法中英雄技能奖励的数据库 ID——传入 heroPowerQuestRewardActor 的 InitQuestRewardActor 调用 |
| BACON_HERO_REWARD_MINION_TYPE | 2750 | 同方法中的并行 tag——与 CARD_DBID 一起传入 questRewardActor 的 InitQuestRewardActor |
| BACON_HERO_HEROPOWER_REWARD_CARD_DBID | 2749 | 英雄技能奖励版本的对应 tag——在 heroPowerQuestRewardActor 的 InitQuestRewardActor 调用中使用 |
| BACON_HERO_HEROPOWER_REWARD_MINION_TYPE | 2751 | 英雄技能奖励的随从类型——传入 heroPowerQuestRewardActor 的 InitQuestRewardActor |
| BACON_HERO_QUEST_REWARD_SDN1 | 4423 | 同方法中并行读取的 SDN tag |
| BACON_HERO_QUEST_REWARD_ALT_TEXT | 4425 | 同方法中并行读取的备用文本 tag |

## 值语义

**类型**：card DB ID（整数引用）

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 无英雄奖励卡牌 |
| N > 0 | 英雄奖励卡牌的 dbf ID，用于加载和展示奖励卡牌 actor |

写入方推测在服务端（对局中根据英雄选择动态设置），客户端只读。
