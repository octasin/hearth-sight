# BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID (2714)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 存储在英雄实体（Hero Entity）上，值为英雄技能（Hero Power）对应的任务奖励的数据库 ID。与 `BACON_HERO_QUEST_REWARD_DATABASE_ID`（2713）配对——2713 存储普通任务奖励 ID，本 tag 存储英雄技能任务奖励 ID。

客户端主要在 `PlayerLeaderboardPlayerOverlay` 中消费此 tag：
- **UpdateHeroPower()**：检查此 tag 值非零时，隐藏英雄技能的原 Actor（因为任务奖励占据了英雄技能位置）
- **UpdateBGQuestRewards()**：检查此 tag 值非零时显示英雄技能任务奖励
- **GetHistoryBoneName()**：有英雄技能任务奖励时使用更大的面板骨骼
- **SetupBGQuestRewardCards()**：读取此 tag 值作为数据库 ID，初始化英雄技能任务奖励的 Actor

值的来源：推测由服务端在游戏初始化时根据英雄的技能任务配置设置。无 dbf 记录。写入方未在客户端代码中。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `UpdateHeroPower()`（行：172-192）

```csharp
private void UpdateHeroPower()
{
    if (this.m_heroPowerActor == null)
    {
        return;
    }
    bool flag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID) != 0;
    this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED);
    // ...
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

当存在英雄技能任务奖励（此 tag != 0）时，隐藏原始英雄技能 Actor——任务奖励卡牌取代了英雄技能的位置。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateBGQuestRewards()`（行：217）

```csharp
bool active = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID) != 0;
```

检查英雄技能任务奖励是否存在，控制奖励卡牌的可见性。

### PlayerLeaderboardPlayerOverlay.cs — `GetHistoryBoneName()`（行：294）

```csharp
bool flag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID) != 0;
bool flag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_DATABASE_ID) != 0;
```

有英雄技能任务奖励或普通任务奖励时，使用 `HistoryPanelBoneWithCustomCard` 以容纳额外卡牌。

### PlayerLeaderboardPlayerOverlay.cs — `SetupBGQuestRewardCards()`（行：1014）

```csharp
int tag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID);
```

读取此 tag 值作为数据库 ID，传给 `InitQuestRewardActor()` 初始化英雄技能任务奖励的 Actor。

### GAME_TAG.cs — 枚举定义（行：1765）

```csharp
BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_QUEST_REWARD_DATABASE_ID | 2713 | 配对 tag——本 tag 存储英雄技能任务奖励 ID，2713 存储普通任务奖励 ID。两者在 SetupBGQuestRewardCards、GetHistoryBoneName 中并列读取 |
| BACON_HERO_QUEST_REWARD_COMPLETED | 2715 | 同系统 tag——UpdateHeroPower 中紧接着读取此 tag（行 178，结果未使用），标记任务是否已完成 |
| BACON_IS_HEROPOWER_QUESTREWARD | 2706 | 互补 tag——2706 标记奖励卡牌类型，本 tag 存储奖励的数据库 ID |

## 值语义

**类型**：数值（数据库 ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无英雄技能任务奖励（默认） |
| > 0 | 英雄技能任务奖励的数据库 ID |

无 CARD_TAG 记录——纯运行时 tag。

## dbf

无 dbf 记录。值由服务端在游戏初始化时根据英雄的技能任务配置设置到 Hero Entity 上，客户端只读。
