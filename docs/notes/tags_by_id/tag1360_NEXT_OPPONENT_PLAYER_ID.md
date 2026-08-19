> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 8 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

# NEXT_OPPONENT_PLAYER_ID (1360)

## 机制

这是一个运行时 tag，存储在己方玩家（FriendlySidePlayer）实体上，表示当前酒馆战棋（Battlegrounds）对局中**下一个对手的玩家 ID**。

客户端在多个子系统中读取此 tag，用于：
1. **战斗面板**：BaconBoard 获取下轮对手信息以准备战斗场景
2. **排行榜 UI**：PlayerLeaderboardManager 用此 tag 在排行榜上标记下一个对手（高亮、眩晕效果、剑图标等），并在回合切换时更新对手显示
3. **酒馆逻辑**：TB_BaconShop 在确定战斗对手、获取敌方英雄 Actor 时使用此 tag

此 tag 的值是一个玩家 ID（整数），由服务端在每回合的匹配阶段后更新。客户端仅读取，不对该 tag 进行写入。

### 值的来源

值的来源和写入方未在客户端代码中——客户端仅读取（GetTag）。推测由服务端在酒馆战棋每回合的战斗匹配阶段计算并设置到 FriendlySidePlayer 实体上。dbf 中无此 tag 的记录（纯运行时 tag）。

### 生命周期

推测由服务端在每回合开始时更新（匹配到新对手后设置新的玩家 ID），对局中动态变化。客户端未发现 SetTag 写入调用，写入方由服务端控制。

## 代码引用

### BaconBoard.cs — 战斗准备（行：677）
```csharp
int tag = friendlySidePlayer.GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);
PetControllerGame petControllerGame;
bool flag = PetGameplayManager.Get().TryGetPet(tag, out petControllerGame);
if (!flag && GameMgr.Get().IsBattlegroundDuoGame())
{
    tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_TEAMMATE_PLAYER_ID);
    flag = PetGameplayManager.Get().TryGetPet(tag, out petControllerGame);
}
```
BaconBoard 读取下个对手的玩家 ID，用于尝试获取该玩家的宠物控制器（宠物外观）。在双打模式下，如果找不到主对手的宠物，还会尝试获取对手队友的宠物。

### PlayerLeaderboardManager.cs — 排行榜（行：523）
```csharp
int tag3 = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);
int playerId = GameState.Get().GetFriendlySidePlayer().GetPlayerId();
bool flag3 = GameState.Get().GetFriendlySidePlayer().HasTag(GAME_TAG.BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT);
bool flag4 = tag2 != tag3;
bool flag5 = (tag != playerId && flag3) || (tag == playerId && !flag3);
```
排行榜逻辑使用 NEXT_OPPONENT_PLAYER_ID 来判断下个对手是谁，结合双打先手标记决定哪个队伍显示眩晕效果。

### PlayerLeaderboardManager.cs — 回合切换（行：568）
```csharp
private void OnTurnChanged(int oldTurn, int newTurn, object userdata)
{
    int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);
    if (GameState.Get().GetCurrentPlayer().IsFriendlySide())
    {
        this.SetNextOpponent(tag);
        this.SetCurrentOpponent(-1);
        this.ApplyIncomingCombatHistory(false);
        return;
    }
```
回合切换时读取下个对手 ID，更新排行榜的对手显示（设置下一个对手、清空当前对手）。

### PlayerLeaderboardManager.cs — 队伍显示（行：857）
```csharp
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);
bool isNextOpponent = playerLeaderboardTeam.IsPlayerOnTeam(tag);
if (!playerLeaderboardTeam.HasBeenShown() && GameState.Get().IsMulliganManagerActive())
{
    playerLeaderboardTeam.SetRevealed(true, isNextOpponent);
}
```
排行榜的每个队伍条目在首次显示时检查是否包含下个对手，以决定是否高亮显示。

### TB_BaconShop.cs — 场景加载（行：271）
```csharp
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);
PlayerLeaderboardManager.Get().SetNextOpponent(tag);
```
游戏场景加载时读取下个对手 ID，传递给排行榜管理器。

### TB_BaconShop.cs — 战斗阶段（行：1395）
```csharp
int tag3 = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);
int playerId = GameState.Get().GetFriendlySidePlayer().GetPlayerId();
bool flag = GameState.Get().GetFriendlySidePlayer().HasTag(GAME_TAG.BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT);
bool flag2 = tag2 != tag3 && tag2 > 0;
```
战斗阶段中比较当前战斗对手和下一个对手，用于触发双打教程提示（英雄交换提示）。

### TB_BaconShop.cs — 敌方英雄获取（行：1848, 2730）
```csharp
// 行 1848 — 备用获取对手 ID
num = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);

// 行 2730 — 获取敌方英雄 Actor
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);
Map<int, global::SharedPlayerInfo> playerInfoMap = GameState.Get().GetPlayerInfoMap();
global::SharedPlayerInfo sharedPlayerInfo = null;
if (playerInfoMap != null && playerInfoMap.ContainsKey(tag))
{
    sharedPlayerInfo = playerInfoMap[tag];
}
```
在无法通过当前战斗 ID 定位对手时，使用 NEXT_OPPONENT_PLAYER_ID 作为备用查询。通过 playerInfoMap 查找对手的 SharedPlayerInfo 以获取其英雄 Actor。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NEXT_OPPONENT_TEAMMATE_PLAYER_ID | 2652 | 双打模式下的队友对手 ID；在 BaconBoard 中作为备选（找不到主对手时查队友） |
| BACON_CURRENT_COMBAT_PLAYER_ID | 2560 | 当前正在战斗的对手 ID；与 NEXT_OPPONENT_PLAYER_ID 对比用于判断双打先手逻辑 |
| BACON_DUO_PLAYER_FIGHTS_FIRST_NEXT_COMBAT | 2646 | 双打先手标记；与 NEXT_OPPONENT_PLAYER_ID 联合使用确定眩晕效果和教程触发 |

## 值语义

**类型**：数值（玩家 ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无下个对手（未匹配或首回合） |
| N (>0) | 下个对手的玩家 ID |

值语义基于代码行为推断——tag 值被直接用于 `PlayerInfoMap.ContainsKey(tag)` 查找和 `SetNextOpponent(tag)` 传递，因此值应为有效的玩家 ID。
