# BACON_HERO_QUEST_REWARD_SDN2 (4424)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_HERO_QUEST_REWARD_SDN2 是 Battlegrounds 英雄实体上的数值 tag，存储英雄任务奖励的第二段脚本数据数值（Script Data Number 2，SDN2）。从名称推断，SDN 系列 tag 用于向客户端传递任务奖励额外参数，绕过卡牌数据系统——这些 tag 由服务端在对局中动态写入。

在 `PlayerLeaderboardPlayerOverlay` 排行榜 UI 中有两处消费：
1. **初始化**（`InitQuestRewardForTeammate`）：读取 SDN2 连同其他 10 个 quest reward tag，传入 `InitQuestRewardActor` 构建任务奖励 Actor
2. **更新**（`UpdateQuestRewardTags`）：重新读取 SDN2 并写入对应 Actor 的 `TAG_SCRIPT_DATA_NUM_1`，确保 tooltip 数据与英雄当前状态同步

此 tag 存在对应的英雄技能版本（`BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2`），结构对称。SDN1（4423）存第一段脚本数据，SDN2（4424）存第二段，ALT_TEXT 存替代文本。三者共同构成任务奖励的 tooltip 参数。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — 任务奖励初始化（行：1014-1026）
```csharp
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
bool result = this.InitQuestRewardActor(ref heroPowerQuestRewardActor, tag, tag4, tag6, tag10, tag11, tag12) & this.InitQuestRewardActor(ref questRewardActor, tag2, tag3, tag5, tag7, tag8, tag9);
```
排行榜 UI 中任务奖励 Actor 初始化。一次性读取英雄实体的 12 个任务奖励相关 tag，其中 SDN1/SDN2/ALT_TEXT 三个 tag 成对出现（英雄技能版 + 普通版），分别组成 heroPowerQuestReward 和 questReward 的参数集。SDN2 是 questReward 参数集的第二段脚本数据。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateQuestRewardTags()`（行：1033-1040）
```csharp
public void UpdateQuestRewardTags()
{
    int tag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_SDN1);
    int tag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_SDN2);
    int tag3 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_ALT_TEXT);
    int tag4 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_SDN1);
    int tag5 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2);
    int tag6 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT);
```
任务奖励 tag 的更新方法。当英雄状态变化时重新读取 SDN1/SDN2/ALT_TEXT，将最新值写入对应 Actor 的 `TAG_SCRIPT_DATA_NUM_1` 以刷新 tooltip 显示。SDN2 对应写入 questReward Actor 的脚本数据。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_QUEST_REWARD_SDN1 | 4423 | 同一参数组——SDN1 和 SDN2 共同传递任务奖励的 tooltip 脚本数据 |
| BACON_HERO_QUEST_REWARD_ALT_TEXT | — | 任务奖励替代文本——同一读取点，构成完整的 tooltip 参数（SDN1 + SDN2 + ALT） |
| BACON_HERO_QUEST_REWARD_DATABASE_ID | 2713 | 任务奖励 dbf ID——同一读取点，决定奖励卡牌 |
| BACON_HERO_REWARD_CARD_DBID | 2748 | 奖励卡牌 dbf ID——关联的奖励配置 tag |
| BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2 | — | 英雄技能版对应 tag——结构对称，为英雄技能奖励提供 SDN2 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无脚本数据（或无任务奖励） |
| N (N > 0) | 脚本数据数值，传入 Actor 的 TAG_SCRIPT_DATA_NUM_1 用于 tooltip 显示 |

写入方由 Battlegrounds 服务端在对局中设置。dbf 无记录——纯运行时 tag。
