# BACON_HERO_HEROPOWER_REWARD_MINION_TYPE (2751)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_HERO_HEROPOWER_REWARD_MINION_TYPE 存储酒馆战棋中**英雄技能奖励**（hero power quest reward）的随从类型（minion type）。这是酒馆战棋英雄奖励系统中 12 个并行 tag 之一。

客户端唯一消费点在 `PlayerLeaderboardPlayerOverlay.SetupBGQuestRewardCards()` 中。该方法是酒馆战棋计分板任务奖励展示的统一入口，一次性读取 12 个奖励相关 tag。2751 被读取为 `tag4`，作为第二个参数传入 `InitQuestRewardActor(ref heroPowerQuestRewardActor, tag, tag4, tag6, ...)`，用于初始化英雄技能奖励的 actor。与 `BACON_HERO_REWARD_MINION_TYPE` (2750) 对应——2750 是普通英雄奖励版本的随从类型。

dbf 无记录——纯运行时 tag。写入方推测在服务端（对局中根据英雄/奖励选择动态设置），客户端只读。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — SetupBGQuestRewardCards（行: 1012-1026）

```csharp
			Actor heroPowerQuestRewardActor = null;
			Actor questRewardActor = null;
			int tag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID);
			int tag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_DATABASE_ID);
			int tag3 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_REWARD_MINION_TYPE);
			int tag4 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_REWARD_MINION_TYPE);
			int tag5 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_REWARD_CARD_DBID);
			int tag6 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_REWARD_CARD_DBID);
			// ... 更多 tag 读取 ...
			bool result = this.InitQuestRewardActor(ref heroPowerQuestRewardActor, tag, tag4, tag6, tag10, tag11, tag12)
				& this.InitQuestRewardActor(ref questRewardActor, tag2, tag3, tag5, tag7, tag8, tag9);
```

tag4（BACON_HERO_HEROPOWER_REWARD_MINION_TYPE）作为 `InitQuestRewardActor` 的第二个参数传入，与数据库 ID（tag=2714）和卡牌 dbf ID（tag6=2749）一起构成英雄技能奖励展示所需数据。

### GAME_TAG.cs — 枚举定义（行: 1781）

```csharp
		BACON_HERO_HEROPOWER_REWARD_MINION_TYPE,
```

## dbf 数据

无 dbf 记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID | 2714 | 同一 InitQuestRewardActor 调用的第一个参数——英雄技能奖励数据库 ID |
| BACON_HERO_HEROPOWER_REWARD_CARD_DBID | 2749 | 同调用的第三个参数——英雄技能奖励卡牌 dbf ID |
| BACON_HERO_REWARD_MINION_TYPE | 2750 | 普通英雄奖励版本的对应 tag——在 questRewardActor 的 InitQuestRewardActor 调用中作为 tag3 |

## 值语义

**类型**：整数（推测为 TAG_RACE 枚举值——随从类型）

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 无随从类型限制 |
| N > 0 | 英雄技能奖励随从的类型值，推测用于过滤/展示对应种族图标 |

写入方推测在服务端（对局中动态设置），客户端只读。
