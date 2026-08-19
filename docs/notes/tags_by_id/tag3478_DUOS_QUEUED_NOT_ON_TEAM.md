# DUOS_QUEUED_NOT_ON_TEAM (3478)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

DUOS_QUEUED_NOT_ON_TEAM 是 Player 实体上的布尔 tag，在 Battlegrounds 双人模式中标记：玩家已排队进入对局，但当前不在双人队伍中（队友已离开/断开/尚未匹配）。从名称推断，此 tag 在玩家通过双人队列进入对局但队伍状态异常时被设置。

在 `GameMenu` 的投降确认流程中，此 tag 用于决定是否展示"离队惩罚"警告。具体逻辑为：当玩家点击投降时，若同时满足以下三个条件：
1. 玩家有 DUOS_QUEUED_NOT_ON_TEAM tag
2. 玩家未被队友抛弃（`PLAYER_ABANDONED_BY_TEAMMATE` 为 false）
3. 对局开启了离队惩罚（`BACON_DUOS_PUNISH_LEAVERS`）

则投降确认弹窗会附加 `LEAVE_TEAMMATE_PENALTY` 警告标识，提示玩家投降将面临排队处罚。

写入方未在客户端代码中——此 tag 由服务端在双人队列匹配过程中设置。

## 代码引用

### GameMenu.cs — 投降确认中的离队惩罚检查（行：412-420）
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
双人 Battlegrounds 排位模式下的投降弹窗逻辑。检查己方玩家是否"排队但不在队伍中"——若是且未被队友抛弃、且对局启用了离队惩罚，则在投降警告中附加 `LEAVE_TEAMMATE_PENALTY` 标识。变量 `flag` 综合了队友已投降和队友抛弃两种退出情况。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ABANDONED_BY_TEAMMATE | 3480 | 队友已抛弃玩家——与 DUOS_QUEUED_NOT_ON_TEAM 互斥检查 |
| BACON_DUOS_PUNISH_LEAVERS | 3494 | 双人离队惩罚开关——三者同时满足才显示处罚警告 |
| EARLY_CONCEDE_POPUP_AVAILABLE | 2340 | 同属投降流程检查——在 GameMenu 的同一代码流中 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常双人队伍状态 |
| 1 | 已排队但不在双人队伍中（队友缺失） |

写入方由服务端控制。dbf 无记录——纯运行时 tag。
