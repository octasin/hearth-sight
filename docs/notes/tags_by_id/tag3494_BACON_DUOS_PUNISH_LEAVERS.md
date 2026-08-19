# BACON_DUOS_PUNISH_LEAVERS (3494)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

此 tag 作为酒馆战棋双打模式中是否惩罚逃跑玩家的开关标记。该 tag 设置在 `TB_BaconShopDuos`（双打模式专属 GameEntity）上，由服务端根据当前规则配置决定。

当玩家尝试在双打模式中投降（concede）时，客户端的投降警告逻辑会检查此 tag。如果 `TB_BaconShopDuos` 实体上此 tag 存在，且队友已排队但不在同一队伍中（`DUOS_QUEUED_NOT_ON_TEAM`），且队友未弃权（无 `PLAYER_ABANDONED_BY_TEAMMATE`），则弹出"离开队友将受惩罚"的警告提示。如果此 tag 不存在，则即使玩家离队也不会触发惩罚警告——意味着该对局不施加逃跑惩罚。

值的写入方未在客户端代码中。推测由服务端在创建双打对局的 GameEntity 时设置，由游戏配置或赛季规则决定。

## 代码引用

### GameMenu.cs — `ShouldShowConcedeWarning()`（行：417）
```csharp
if (GameMgr.Get().IsRankedBattlegroundsDuoGame())
{
	GameState gameState2 = GameState.Get();
	TB_BaconShopDuos tb_BaconShopDuos = ((gameState2 != null) ? gameState2.GetGameEntity() : null) as TB_BaconShopDuos;
	bool flag = this.m_teammateConceded || friendlySidePlayer.HasTag(GAME_TAG.PLAYER_ABANDONED_BY_TEAMMATE);
	if (friendlySidePlayer.HasTag(GAME_TAG.DUOS_QUEUED_NOT_ON_TEAM) && !flag && tb_BaconShopDuos.HasTag(GAME_TAG.BACON_DUOS_PUNISH_LEAVERS))
	{
		warning |= GameMenu.CONCEDE_WARNING.LEAVE_TEAMMATE_PENALTY;
	}
}
```

三重条件判断（行 417）：玩家处于"排队但不在队"状态 + 队友未弃权 + TB_BaconShopDuos 携带此 tag。三项全部满足时才设置 `LEAVE_TEAMMATE_PENALTY` 警告标记，后续 UI 据此弹出惩罚提示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DUOS_QUEUED_NOT_ON_TEAM | 3478 | 同一条件判断中的前置条件——玩家排队但不在同一队伍中 |
| PLAYER_ABANDONED_BY_TEAMMATE | 3480 | 同一条件判断中的排除条件——队友已弃权则无需警告 |

## 值语义

**类型**：布尔（HasTag 检测）

| 值 | 含义 |
|----|------|
| 存在（HasTag 为 true） | 该对局启用逃跑惩罚（离开队友将触发惩罚警告） |
| 不存在（HasTag 为 false） | 该对局不启用逃跑惩罚 |
