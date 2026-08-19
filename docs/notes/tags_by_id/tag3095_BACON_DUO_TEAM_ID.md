# BACON_DUO_TEAM_ID (3095)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 7 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_DUO_TEAM_ID 存储酒馆战棋双打（Duos）模式中玩家所属队伍的 ID。该 tag 标注在玩家实体或英雄实体上，用于在双打模式中将两个玩家关联为一队。

消费场景：

**PlayerLeaderboardManager**：构建排行榜时，通过 `playerHero.GetTag(GAME_TAG.BACON_DUO_TEAM_ID)` 获取队伍 ID（行 132、760）。如果英雄实体上的 tag 值为 0（未设置），则 fallback 到 controller（玩家实体）上的 tag 值（行 135、763）。非双打模式中则使用 `PLAYER_ID` 作为团队分组依据。

**MulliganManager**：在起手换牌阶段排序对手英雄时，按 BACON_DUO_TEAM_ID 对对手 Actor 列表进行排序（行 3806）——确保同一队伍的两个对手的 hero 在视觉上相邻排列。

**DuosPopupTutorial**：在双打教程中，通过 GetTag 获取队伍的 ID（行 193、268），然后用该 ID 在 `PlayerLeaderboardManager` 中查找对应的队伍数据以定位 UI popup 的显示位置。

dbf 中无记录——该 tag 的值由服务端在对局开始时动态分配（每个双打队伍获得一个唯一 ID）。

### 值的来源

推测由服务端在对局创建时分配。客户端通过 GetTag 消费，未发现写入逻辑。

### 生命周期

对局开始时由服务端设置，在排行榜构建、英雄排序和教程 UI 中被消费。对局中值不变化（队伍 ID 是固定的）。

## 代码引用

### PlayerLeaderboardManager.cs — 构建排行榜队伍分组（行：130-143）

```csharp
int playerTeamId = 0;
string input;
if (GameMgr.Get().IsBattlegroundDuoGame())
{
    playerTeamId = playerHero.GetTag(GAME_TAG.BACON_DUO_TEAM_ID);
    if (playerTeamId == 0)
    {
        playerTeamId = playerHero.GetController().GetTag(GAME_TAG.BACON_DUO_TEAM_ID);
    }
    input = this.DUOS_TEAM_LEADERBOARD_CONTAINER_PREFAB;
}
else
{
    playerTeamId = playerHero.GetTag(GAME_TAG.PLAYER_ID);
    input = this.SOLO_TEAM_LEADERBOARD_CONTAINER_PREFAB;
}
if (!this.m_addedContainerForTeamId.Any((int t) => t == playerTeamId))
```

消费代码：双打模式中从英雄实体读取队伍 ID，若为 0 则 fallback 到 controller。非双打模式中用 PLAYER_ID（每个玩家独立）。

### PlayerLeaderboardManager.cs — 排行榜 tile 队伍分配（行：758-769）

```csharp
if (GameMgr.Get().IsBattlegroundDuoGame())
{
    component.TeamId = entity.GetTag(GAME_TAG.BACON_DUO_TEAM_ID);
    if (component.TeamId == 0)
    {
        component.TeamId = entity.GetController().GetTag(GAME_TAG.BACON_DUO_TEAM_ID);
    }
}
else
{
    component.TeamId = entity.GetTag(GAME_TAG.PLAYER_ID);
}
```

消费代码：与上面的 fallback 逻辑一致——双打模式用 BACON_DUO_TEAM_ID，0 时回退到 controller。非双打用 PLAYER_ID。

### MulliganManager.cs — 起手换牌对手排序（行：3804-3807）

```csharp
List<Actor> opponentActorList = new List<Actor>(this.opponentHeroActors.Values);
if (GameMgr.Get().IsBattlegroundDuoGame())
{
    opponentActorList.Sort((Actor a, Actor b) => a.GetEntity().GetTag(GAME_TAG.BACON_DUO_TEAM_ID).CompareTo(b.GetEntity().GetTag(GAME_TAG.BACON_DUO_TEAM_ID)));
}
```

消费代码：按队伍 ID 排序对手英雄，使同队伍的两个对手在视觉上相邻显示。

### DuosPopupTutorial.cs — 教程 UI 定位（行：193-194 和 268-269）

```csharp
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_DUO_TEAM_ID);
PlayerLeaderboardTeam teamForTeamId = PlayerLeaderboardManager.Get().GetTeamForTeamId(tag);
```

消费代码：用队伍 ID 查找队伍数据，定位教程 popup 的显示位置。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ID | 30 | 非双打模式中的替代方案——BACON_DUO_TEAM_ID 为双打分组，PLAYER_ID 为单人独立 |

## 值语义

**类型**：数值（team ID）

| 值 | 含义 |
|----|------|
| > 0 | 有效的队伍 ID——用于排行榜分组、英雄排序、教程 UI 定位 |
| 0 | 未分配——fallback 到 controller 上的 tag 值 |
