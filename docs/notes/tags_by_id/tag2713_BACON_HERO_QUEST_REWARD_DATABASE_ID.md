# BACON_HERO_QUEST_REWARD_DATABASE_ID (2713)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 存储在英雄实体（Hero Entity）上，值为英雄任务奖励的数据库 ID（用于加载奖励卡牌或判断奖励是否存在）。它属于酒馆战棋任务奖励系统中的核心配置 tag 之一。

客户端在 `PlayerLeaderboardPlayerOverlay` 中多处使用：
- **UpdateBGQuestRewards()**：读取此 tag 值非零时表示有任务奖励（还需 `BattlegroundsAllowQuests()` 返回 true），控制奖励卡牌 Actor 的显示
- **GetHistoryBoneName()**：用于判断历史记录面板的骨骼名称——有任务奖励时需要更大的面板空间（`HistoryPanelBoneWithCustomCard`）
- **SetupBGQuestRewardCards()**：读取此 tag 的值作为奖励卡牌的数据库 ID，用于初始化奖励卡牌的 Actor

在 Entity.cs 中被用于一个 tag 范围比较（`tag - BACON_HERO_QUEST_REWARD_DATABASE_ID > 3`），作为酒馆战棋任务奖励相关 tag 组（2713-2716）的基准 ID。

值的来源：推测由服务端在游戏初始化时根据英雄的任务配置设置。无 dbf 记录。写入方未在客户端代码中。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `SetupBGQuestRewardCards()`（行：1008-1026）

```csharp
int tag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID);
int tag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_DATABASE_ID);
int tag3 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_REWARD_MINION_TYPE);
// ... reads 12 reward-related tags total
bool result = this.InitQuestRewardActor(ref heroPowerQuestRewardActor, tag, tag4, tag6, ...) 
            & this.InitQuestRewardActor(ref questRewardActor, tag2, tag3, tag5, ...);
```

同时读取英雄技能任务奖励和普通任务奖励的数据库 ID，分别初始化对应的奖励卡牌 Actor。本 tag（tag2）是普通任务奖励的数据库 ID。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateBGQuestRewards()`（行：206-219）

```csharp
bool active = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID) != 0;
bool flag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_COMPLETED) != 0;
bool active2 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_DATABASE_ID) != 0 
            && GameState.Get().BattlegroundsAllowQuests();
```

检查任务奖励是否存在（本 tag != 0 且允许任务）来控制任务奖励卡牌的显示。

### PlayerLeaderboardPlayerOverlay.cs — `GetHistoryBoneName()`（行：294-300）

```csharp
bool flag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID) != 0;
bool flag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_DATABASE_ID) != 0;
if (!flag && !flag2)
{
    return "HistoryPanelBone" + str;
}
return "HistoryPanelBoneWithCustomCard" + str;
```

有任意类型的任务奖励（英雄技能或普通）时，使用更大的面板骨骼名称以容纳额外卡牌显示。

### Entity.cs — tag 组比较（行：1048）

```csharp
if (tag - GAME_TAG.BACON_HERO_QUEST_REWARD_DATABASE_ID > 3)
{
    return;
}
```

本 tag 作为任务奖励 tag 组（2713-2716）的基准 ID，用于范围判断——差值 ≤ 3 表示属于该组，继续处理 PlayerLeaderboard 相关逻辑。

### GAME_TAG.cs — 枚举定义（行：1763）

```csharp
BACON_HERO_QUEST_REWARD_DATABASE_ID = 2713,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID | 2714 | 配对 tag——本 tag 存储普通任务奖励 ID，2714 存储英雄技能任务奖励 ID。两者在 SetupBGQuestRewardCards 中并列读取 |
| BACON_HERO_QUEST_REWARD_COMPLETED | 2715 | 同系统 tag——本 tag 存储奖励数据库 ID，2715 标记该奖励是否已完成 |

## 值语义

**类型**：数值（数据库 ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无任务奖励 |
| > 0 | 任务奖励的数据库 ID |

无 CARD_TAG 记录——纯运行时 tag。

## dbf

无 dbf 记录。值由服务端在游戏初始化时根据英雄配置设置到 Hero Entity 上，客户端只读。
