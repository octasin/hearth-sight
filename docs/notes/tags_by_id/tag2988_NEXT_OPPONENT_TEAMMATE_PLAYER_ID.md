# NEXT_OPPONENT_TEAMMATE_PLAYER_ID (2988)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

NEXT_OPPONENT_TEAMMATE_PLAYER_ID 存储酒馆战棋双人模式中下一个对手的队友玩家 ID。该 tag 位于 FriendlySidePlayer（友好方玩家实体）上，作为双人模式宠物加载的回退机制——当通过 NEXT_OPPONENT_PLAYER_ID 无法找到对手宠物时，尝试通过此 tag 查找对手队友的宠物。

在 `BaconBoard` 的战斗棋盘渲染中，游戏需要加载对手的宠物装饰。首先通过 `NEXT_OPPONENT_PLAYER_ID` 查找对手本人（tag 1360）；如果找不到（在双人模式下对手可能不是直接对战目标），则回退到 `NEXT_OPPONENT_TEAMMATE_PLAYER_ID`——即对手在双人配对中的队友 ID。这个回退逻辑仅在双人模式（`IsBattlegroundDuoGame()`）下生效。

dbf 中无此 tag 的记录，值完全由服务端管理。

### 值的来源

推测由服务端在双人模式对局中写入 FriendlySidePlayer。写入方未在客户端代码中。

### 生命周期

在战斗阶段棋盘渲染时被读取一次（`BaconBoard` 加载宠物）。推测每回合战斗前由服务端更新，指向下一对手的队友。

## 代码引用

### BaconBoard.cs — 对手宠物加载的回退逻辑（行：677-684）

```csharp
int tag = friendlySidePlayer.GetTag(GAME_TAG.NEXT_OPPONENT_PLAYER_ID);
PetControllerGame petControllerGame;
bool flag = PetGameplayManager.Get().TryGetPet(tag, out petControllerGame);
if (!flag && GameMgr.Get().IsBattlegroundDuoGame())
{
	tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.NEXT_OPPONENT_TEAMMATE_PLAYER_ID);
	flag = PetGameplayManager.Get().TryGetPet(tag, out petControllerGame);
}
if (flag)
{
	// ... load opponent's pet for board corner decoration
}
```

**消费代码**：两步回退——先用 NEXT_OPPONENT_PLAYER_ID 查找对手宠物，失败且在双人模式时用 NEXT_OPPONENT_TEAMMATE_PLAYER_ID 查找对手队友的宠物。找到后加载宠物用于棋盘右上角的装饰。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NEXT_OPPONENT_PLAYER_ID | 1360 | 同代码块——主查找路径，优先于 NEXT_OPPONENT_TEAMMATE_PLAYER_ID 使用。两者组成双人模式的双层对手宠物查找 |

## 值语义

**类型**：整数（playerId）

| 值 | 含义 |
|----|------|
| 0 | 无对手队友（非双人模式或对手无队友） |
| >0 | 对手队友的玩家 ID——用于查找对手队友的宠物 |
