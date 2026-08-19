# BACON_HERO_HEROPOWER_REWARD_CARD_DBID (2749)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_HERO_HEROPOWER_REWARD_CARD_DBID 存储酒馆战棋中**英雄技能奖励**（hero power quest reward）的卡牌 dbf ID。与 BACON_HERO_REWARD_CARD_DBID (2748) 对应——2748 是普通英雄奖励的卡牌 ID，2749 是英雄技能奖励的卡牌 ID。

客户端唯一消费点在 `PlayerLeaderboardPlayerOverlay.SetupBGQuestRewardCards()` 中。该方法是酒馆战棋计分板任务奖励展示的统一入口，一次性读取 12 个奖励相关 tag。2749 被读取为 `tag6`，作为第四个参数传入 `InitQuestRewardActor(ref heroPowerQuestRewardActor, tag, tag4, tag6, ...)`，用于初始化**英雄技能**奖励的卡牌 actor。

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

tag6（BACON_HERO_HEROPOWER_REWARD_CARD_DBID）被传入 `InitQuestRewardActor` 用于初始化英雄技能奖励的卡牌 actor（heroPowerQuestRewardActor）。与普通英雄奖励版本 tag5（2748）在 questRewardActor 调用中的角色对称。

### GAME_TAG.cs — 枚举定义（行: 1777）

```csharp
		BACON_HERO_HEROPOWER_REWARD_CARD_DBID,
```

## dbf 数据

无 dbf 记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_REWARD_CARD_DBID | 2748 | 普通英雄奖励的对应 tag——在 questRewardActor 的 InitQuestRewardActor 调用中占据相同角色 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID | 2714 | 同一 InitQuestRewardActor 调用中的第一个参数——英雄技能奖励的数据库 ID |
| BACON_HERO_HEROPOWER_REWARD_MINION_TYPE | 2751 | 同调用中的第二个参数（tag4）——英雄技能奖励的随从类型 |

## 值语义

**类型**：card DB ID（整数引用）

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 无英雄技能奖励卡牌 |
| N > 0 | 英雄技能奖励卡牌的 dbf ID，用于加载和展示对应卡牌 actor |

写入方推测在服务端（对局中动态设置），客户端只读。
