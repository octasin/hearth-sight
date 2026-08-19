# PLAYER_ABANDONED_BY_TEAMMATE (3480)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

PLAYER_ABANDONED_BY_TEAMMATE 是 Player 实体上的布尔 tag，标记该玩家已被双人 Battlegrounds 队友抛弃（队友已投降或离开，导致该玩家独自继续对局）。

在 `GameMenu` 的投降确认流程中，此 tag 与 `DUOS_QUEUED_NOT_ON_TEAM` 互斥检查：当玩家尝试投降时，若已被队友抛弃（此 tag 为 true），则不会触发 `LEAVE_TEAMMATE_PENALTY` 离队惩罚警告——因为队友已经不在了，额外惩罚没有意义。该检查还综合了 `m_teammateConceded` 本地标记（队友已投降的内部状态），两者任一为 true 即判定为"队友已离开"。

写入方未在客户端代码中——此 tag 由服务端在队友投降/离开时设置。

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
双人 Battlegrounds 排位模式下的投降弹窗逻辑。变量 `flag` 综合了本地队友投降标记和 PLAYER_ABANDONED_BY_TEAMMATE tag——任一为 true 即跳过离队惩罚警告。只有当 DUOS_QUEUED_NOT_ON_TEAM 为 true 且未被队友抛弃且离队惩罚开启时，才附加 `LEAVE_TEAMMATE_PENALTY`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DUOS_QUEUED_NOT_ON_TEAM | 3478 | 同一条判断链——三者（排队但不在队 + 未被抛弃 + 惩罚开启）同时满足才处罚 |
| BACON_DUOS_PUNISH_LEAVERS | 3494 | 双人离队惩罚开关——PLAYER_ABANDONED 为 true 时跳过此处罚 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 未被队友抛弃 |
| 1 | 已被队友抛弃（队友已投降或离开） |

写入方由服务端控制。dbf 无记录——纯运行时 tag。
