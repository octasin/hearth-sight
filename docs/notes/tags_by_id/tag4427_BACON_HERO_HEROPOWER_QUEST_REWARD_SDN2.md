# BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2 (4427)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2 是 Battlegrounds 英雄实体上的数值 tag，存储**英雄技能任务奖励**的第二段脚本数据数值（Script Data Number 2）。与 `BACON_HERO_QUEST_REWARD_SDN2`（4424）结构对称——前者服务于英雄技能（Hero Power）维度的任务奖励，后者服务于普通任务奖励。

在 `PlayerLeaderboardPlayerOverlay` 中有两处消费：
1. **初始化**：作为 heroPowerQuestReward 参数集（SDN1 + SDN2 + ALT_TEXT）的一部分，与 DATABASE_ID、MINION_TYPE、CARD_DBID 等一起传入 `InitQuestRewardActor` 构建英雄技能任务奖励 Actor
2. **更新**：在 `UpdateQuestRewardTags()` 中重新读取，将最新值写入 heroPower Quest Reward Actor 的脚本数据 tag，确保 tooltip 与英雄状态同步

写入方由 Battlegrounds 服务端在对局中动态设置。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — 初始化与更新（行：1024, 1039）
```csharp
// InitQuestRewardForTeammate() — 行 1014-1026
int tag11 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2);
// ... 与 tag10(SDN1), tag12(ALT_TEXT) 一同传入 InitQuestRewardActor

// UpdateQuestRewardTags() — 行 1039
int tag5 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2);
// ... 后续写入 heroPower Quest Reward Actor 的 tag
```
初始化时作为 heroPowerQuestReward 参数集的 SDN2 成员（行 1024）。更新时重新读取（行 1039），值写入对应 Actor 以刷新 tooltip 显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_QUEST_REWARD_SDN2 | 4424 | 普通版对应 tag——同角色、不同维度 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_SDN1 | 4426 | 同一参数组的第一段数据 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT | 4428 | 同一参数组的替代文本 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID | — | 英雄技能任务奖励 dbf ID——同一读取点 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无脚本数据（或无英雄技能任务奖励） |
| N (N > 0) | 脚本数据数值，用于 heroPower Quest Reward tooltip |

写入方由 Battlegrounds 服务端设置。dbf 无记录——纯运行时 tag。
