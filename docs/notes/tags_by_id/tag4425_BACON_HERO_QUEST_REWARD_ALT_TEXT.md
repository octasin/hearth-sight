# BACON_HERO_QUEST_REWARD_ALT_TEXT (4425)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_HERO_QUEST_REWARD_ALT_TEXT 是 Battlegrounds 英雄实体上的数值 tag，存储英雄任务奖励的替代文本参数。与 SDN1（4423）和 SDN2（4424）组成三参数组（SDN1 + SDN2 + ALT_TEXT），共同向客户端传递任务奖励 tooltip 所需的数据。SDN 系列存脚本数据数值，ALT_TEXT 存替代文本标识（推测为字符串 ID 或本地化键值）。

在 `PlayerLeaderboardPlayerOverlay` 中有两处消费：
1. **初始化**：与其他 11 个 quest reward tag 一起读取，传入 `InitQuestRewardActor` 构建任务奖励 Actor
2. **更新**：在 `UpdateQuestRewardTags()` 中重新读取，写入 Actor 的 tag 以刷新 tooltip

此 tag 与 `BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT`（4428）结构对称——前者服务于普通任务奖励，后者服务于英雄技能任务奖励。写入方由 Battlegrounds 服务端在对局中动态设置。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — 初始化与更新（行：1022, 1037）
```csharp
// InitQuestRewardForTeammate() — 行 1014-1026
int tag9 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_ALT_TEXT);
// ... 与其他 tag 一起传入 InitQuestRewardActor 构建 questReward Actor

// UpdateQuestRewardTags() — 行 1037
int tag3 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_ALT_TEXT);
// ... 后续写入 questReward Actor 的 tag 以刷新 tooltip
```
两处读取：初始化时与 SDN1/SDN2 共同组成 questReward 参数集（行 1022），更新时重新读取最新值（行 1037）写入对应 Actor。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_QUEST_REWARD_SDN1 | 4423 | 同一参数组——SDN1/SDN2/ALT_TEXT 三者共同构成任务奖励 tooltip 数据 |
| BACON_HERO_QUEST_REWARD_SDN2 | 4424 | 同一参数组 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT | 4428 | 英雄技能版对应 tag——结构对称 |

## 值语义

**类型**：数值（推测为字符串/本地化键值标识）

| 值 | 含义 |
|----|------|
| 0 | 无替代文本 |
| N (N > 0) | 替代文本标识——传入 Actor 用于 tooltip 渲染 |

写入方由 Battlegrounds 服务端设置。dbf 无记录——纯运行时 tag。
