# BACON_HERO_HEROPOWER_QUEST_REWARD_SDN1 (4426)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_HERO_HEROPOWER_QUEST_REWARD_SDN1 是 Battlegrounds 英雄实体上的数值 tag，存储**英雄技能任务奖励**的第一段脚本数据数值（Script Data Number 1）。这是英雄技能版的 SDN1——与普通任务奖励的 `BACON_HERO_QUEST_REWARD_SDN1`（4423）结构对称，服务于英雄技能（Hero Power）维度的任务奖励显示。

在 `PlayerLeaderboardPlayerOverlay` 中有两处消费：
1. **初始化**：与其他 11 个 quest reward tag 一起读取，作为 heroPowerQuestReward 参数集的一部分传入 `InitQuestRewardActor`
2. **更新**：在 `UpdateQuestRewardTags()` 中重新读取，写入 heroPower Quest Reward Actor 的 `TAG_SCRIPT_DATA_NUM_1`

SDN1/SDN2/ALT_TEXT 三个一组（对英雄技能版和普通版各有独立的一组），共同传递任务奖励 tooltip 的脚本参数。写入方由 Battlegrounds 服务端在对局中动态设置。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — 初始化与更新（行：1023, 1038）
```csharp
// InitQuestRewardForTeammate() — 行 1014-1026
int tag10 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_SDN1);
int tag11 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2);
int tag12 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT);
// ... 传入 InitQuestRewardActor 构建 heroPowerQuestReward Actor

// UpdateQuestRewardTags() — 行 1038
int tag4 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_SDN1);
// ... 后续写入 heroPower Quest Reward Actor 的 TAG_SCRIPT_DATA_NUM_1
```
初始化时与同组的 SDN2 和 ALT_TEXT 一同构成 heroPowerQuestReward 参数（行 1023）。更新时重新读取（行 1038）并写入对应 Actor 的脚本数据 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_QUEST_REWARD_SDN1 | 4423 | 普通版对应 tag——同角色、不同维度（任务奖励 vs 英雄技能任务奖励） |
| BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2 | 4427 | 同一参数组的第二段数据 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT | 4428 | 同一参数组的替代文本 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID | — | 英雄技能任务奖励 dbf ID——同一读取点 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无脚本数据（或无英雄技能任务奖励） |
| N (N > 0) | 脚本数据数值，传入 Actor 的 TAG_SCRIPT_DATA_NUM_1 用于 tooltip |

写入方由 Battlegrounds 服务端设置。dbf 无记录——纯运行时 tag。
