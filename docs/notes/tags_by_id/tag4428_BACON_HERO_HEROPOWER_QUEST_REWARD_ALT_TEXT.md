# BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT (4428)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT 是 Battlegrounds 英雄实体上的数值 tag，存储**英雄技能任务奖励**的替代文本参数。与 `BACON_HERO_QUEST_REWARD_ALT_TEXT`（4425）结构对称——前者服务于英雄技能任务奖励，后者服务于普通任务奖励。

在 `PlayerLeaderboardPlayerOverlay` 中与 SDN1（4426）、SDN2（4427）组成 heroPowerQuestReward 的三参数组（SDN1 + SDN2 + ALT_TEXT），共同向客户端传递英雄技能任务奖励 tooltip 所需的数据。SDN 系列存脚本数据数值，ALT_TEXT 存替代文本标识（推测为字符串 ID 或本地化键值）。

消费方式和生命周期与同组的 SDN 系列完全一致：初始化时与其他 tag 一起传入 `InitQuestRewardActor`，更新时从英雄实体重新读取并写入对应 Actor。

写入方由 Battlegrounds 服务端在对局中动态设置。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — 初始化与更新（行：1025, 1040）
```csharp
// InitQuestRewardForTeammate() — 行 1014-1026
int tag12 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT);
// ... 与 tag10(SDN1), tag11(SDN2) 一同传入 InitQuestRewardActor

// UpdateQuestRewardTags() — 行 1040
int tag6 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT);
// ... 后续写入 heroPower Quest Reward Actor 的 tag
```
初始化时作为 heroPowerQuestReward 参数集的 ALT_TEXT 成员（行 1025）。更新时重新读取最新值（行 1040）写入对应 Actor。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_QUEST_REWARD_ALT_TEXT | 4425 | 普通版对应 tag——同角色、不同维度 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_SDN1 | 4426 | 同一参数组的第一段脚本数据 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2 | 4427 | 同一参数组的第二段脚本数据 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_DATABASE_ID | — | 英雄技能任务奖励 dbf ID——同一读取点 |

## 值语义

**类型**：数值（推测为字符串/本地化键值标识）

| 值 | 含义 |
|----|------|
| 0 | 无替代文本 |
| N (N > 0) | 替代文本标识——传入 Actor 用于 heroPower Quest Reward tooltip |

写入方由 Battlegrounds 服务端设置。dbf 无记录——纯运行时 tag。
