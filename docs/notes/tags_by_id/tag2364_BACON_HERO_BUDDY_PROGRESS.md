# BACON_HERO_BUDDY_PROGRESS (2364)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_HERO_BUDDY_PROGRESS 是酒馆战棋中追踪英雄伙伴（Hero Buddy）获取进度的数值 tag。它存储当前伙伴进度条的填充值（0-100），与 `BACON_PLAYER_NUM_HERO_BUDDIES_GAINED`（已获取的伙伴数量）配合，驱动英雄伙伴进度条 UI 的显示。

客户端在 `HeroBuddyWidgetProgressBar.cs` 中读取此 tag，按公式 `progress = 100 * numBuddiesGained + buddyProgress` 计算总进度值（上限 200），然后更新进度条的填充比例。此 tag 还在 `Entity.cs` 的 tag 变更回调中被检查，但其处理为 fall-through（未触发特定逻辑），仅作为相关 tag 群组的一个分支判断。

### 值的来源

值由服务端控制——推测在玩家满足伙伴获取条件（如购买随从、升级酒馆等）时递增。客户端只读取此 tag 以更新 UI，无写入代码。

### 生命周期

对局中随玩家进度累积而变化。每获得一个新伙伴后，此 tag 可能重置为 0 以开始下一轮进度追踪。对局结束后不再使用。

## 代码引用

### Entity.cs — tag 变更处理（行：1044）

```csharp
if (tag <= GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN1)
{
    if (tag <= GAME_TAG.BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED)
    {
        if (tag != GAME_TAG.BACON_HERO_BUDDY_PROGRESS)
        {
            if (tag != GAME_TAG.IMMOLATESTAGE)
            {
                if (tag - GAME_TAG.BACON_HERO_QUEST_REWARD_DATABASE_ID > 3)
                {
                    return;
                }
                PlayerLeaderboardManager playerLeaderboardManager2 =
                    PlayerLeaderboardManager.Get();
```

在 Entity 的 tag 变更处理回调中，`BACON_HERO_BUDDY_PROGRESS` 作为条件分支中的一个判断项。当 tag 等于此值时，代码跳过后续的 IMMOLATESTAGE 和 QUEST_REWARD 分支，推测此分支的作用是避免伙伴进度变更被误识别为其他 tag 事件触发无关 UI 更新。该路径中无针对此 tag 的特定 UI 更新操作——伙伴进度的 UI 展示由 HeroBuddyWidgetProgressBar 独立读取驱动。

### HeroBuddyWidgetProgressBar.cs — 进度条更新（行：26）

```csharp
Player player = component.GetEntity().IsControlledByOpposingSidePlayer()
    ? gameState.GetOpposingSidePlayer()
    : gameState.GetFriendlySidePlayer();
Entity entity = (player != null) ? player.GetHero() : null;
int num = (entity == null) ? 0
    : entity.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
int num2 = (entity == null) ? 0
    : entity.GetTag(GAME_TAG.BACON_HERO_BUDDY_PROGRESS);
int num3 = 100 * num + num2;
if (num3 > 200)
{
    num3 = 200;
}
this.UpdateProgressBar((float)num3 / 200f);
```

读取英雄实体的 `BACON_PLAYER_NUM_HERO_BUDDIES_GAINED`（已获取伙伴数）和 `BACON_HERO_BUDDY_PROGRESS`（当前进度），计算总进度值：`已获取数 * 100 + 当前进度`，上限 200（即最多 2 个伙伴，每个满进度 100）。将结果映射为 0.0-1.0 的浮点数用于进度条 UI。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PLAYER_NUM_HERO_BUDDIES_GAINED | 2346 | 与 PROGRESS 共同计算总进度：`100 * GAINED + PROGRESS` |
| BACON_HERO_HEROPOWER_QUEST_REWARD_COMPLETED | 2716 | 同一 tag 变更处理段中的相邻分支 tag |

## 值语义

**类型**：数值（进度值，推测范围 0-100，从公式 `100 * GAINED + PROGRESS ≤ 200` 推导）

| 值 | 含义 |
|----|------|
| 0 | 当前无进度或刚获取伙伴后重置 |
| 1-99 | 当前伙伴进度的填充值 |
| 100 | 当前伙伴进度已满，可获取新伙伴 |

## dbf

dbf 无记录——此 tag 为纯运行时 tag，值由服务端根据对局中玩家的伙伴获取条件累积进度动态写入。
