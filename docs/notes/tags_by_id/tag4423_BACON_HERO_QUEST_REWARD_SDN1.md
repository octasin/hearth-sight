# BACON_HERO_QUEST_REWARD_SDN1 (4423)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: GetTag, 2 files, 3 call sites | depth: standard
> `_classify.py` → dbf: 0 records () | card_tag: 0 cards
> dbf_richness: sparse — dbf 无记录，纯运行时 tag

## 机制

此 tag 是酒馆战棋英雄任务奖励的 TAG_SCRIPT_DATA_NUM_1 数据槽位。存储在英雄实体上，携带任务奖励的第一组脚本数值（如攻击力加成值、生命值加成值等）。

在酒馆战棋中，英雄的任务奖励通过一套 SDN 体系配置：`BACON_HERO_QUEST_REWARD_SDN1`、`SDN2`、`ALT_TEXT`（以及英雄技能奖励的 `HEROPOWER_QUEST_REWARD_SDN1/SDN2/ALT_TEXT`）。这些 tag 的值由服务端根据任务进度动态更新。

客户端在 `PlayerLeaderboardPlayerOverlay` 中读取这些值，用于在排行榜上渲染任务奖励的视觉效果和数值显示。Entity 的 `OnTagChanged` 中，SDN 系列 tag 的变化触发排行榜通知刷新。

### 值的来源

运行时由服务端根据任务进度/奖励效果动态设置。

### 生命周期

任务进度变化时服务端更新对应 SDN 值。客户端在排行榜渲染时读取。

## 代码引用

### Entity.cs — OnTagChanged handler（行 1184）

```csharp
else if (tag != GAME_TAG.SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT)
{
    if (tag - GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3 > 2)
    {
        if (tag - GAME_TAG.BACON_HERO_QUEST_REWARD_SDN1 > 5)
        {
            return;
        }
        PlayerLeaderboardManager playerLeaderboardManager4 = PlayerLeaderboardManager.Get();
        if (playerLeaderboardManager4 == null)
        {
            return;
        }
        playerLeaderboardManager4.NotifyPlayerTileEvent(base.GetTag(GAME_TAG.PLAYER_ID), PlayerLeaderboardManager.PlayerTileEvent.QUEST_REWARD_TAG_UPDATE, true);
        return;
```

在 Entity 的 OnTagChanged 中，范围检查 `tag - GAME_TAG.BACON_HERO_QUEST_REWARD_SDN1 > 5` 覆盖 6 个连续 tag：SDN1(0)、SDN2(1)、ALT_TEXT(2)、HEROPOWER_SDN1(3)、HEROPOWER_SDN2(4)、HEROPOWER_ALT_TEXT(5)。任一变化时通知排行榜管理器刷新任务奖励显示。

### PlayerLeaderboardPlayerOverlay.cs — `InitQuestReward()`（行 1020）

```csharp
int tag7 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_SDN1);
int tag8 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_SDN2);
int tag9 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_ALT_TEXT);
int tag10 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_SDN1);
int tag11 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2);
int tag12 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT);
bool result = this.InitQuestRewardActor(ref heroPowerQuestRewardActor, tag, tag4, tag6, tag10, tag11, tag12) & this.InitQuestRewardActor(ref questRewardActor, tag2, tag3, tag5, tag7, tag8, tag9);
```

在初始化排行榜上的任务奖励 Actor 时，读取所有 SDN 系列 tag 并传入 `InitQuestRewardActor()`。SDN1 作为第五个参数传入（tag7），用于配置任务奖励 Actor 的 `TAG_SCRIPT_DATA_NUM_1`。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateQuestRewardTags()`（行 1035）

```csharp
public void UpdateQuestRewardTags()
{
    int tag = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_SDN1);
    int tag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_SDN2);
    int tag3 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_QUEST_REWARD_ALT_TEXT);
    ...
    if (this.m_questRewardActor != null)
    {
        if (tag != 0)
        {
            this.m_questRewardActor.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, tag);
```

在更新任务奖励 tag 时，读取 SDN1 的值。若非 0，将其写入任务奖励 Actor 的 EntityDef 中作为 `TAG_SCRIPT_DATA_NUM_1`，驱动奖励 Actor 的视觉效果更新（如显示数值变化）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_QUEST_REWARD_SDN2 | 4424 | 同级 SDN 槽位——任务奖励第二组脚本数据 |
| BACON_HERO_QUEST_REWARD_ALT_TEXT | 4425 | 同级槽位——任务奖励备用文本 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_SDN1 | 4426 | 对应的英雄技能奖励 SDN1 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_SDN2 | 4427 | 对应的英雄技能奖励 SDN2 |
| BACON_HERO_HEROPOWER_QUEST_REWARD_ALT_TEXT | 4428 | 对应的英雄技能奖励备用文本 |
| TAG_SCRIPT_DATA_NUM_1 | 2 | 目标 tag——SDN1 的值被写入此 tag 以驱动 Actor 渲染 |

## 值语义

**类型**：数值（TAG_SCRIPT_DATA_NUM_1 数据）

| 值 | 含义 |
|----|------|
| 0 | 无任务奖励数据 |
| N | 任务奖励的第一组脚本数值（具体含义由任务/奖励卡牌定义） |
