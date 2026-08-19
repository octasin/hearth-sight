# CURRENT_PLAYER (23)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 3 files, 5 call sites | `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards | depth: standard

## 机制

CURRENT_PLAYER 是玩家实体上的布尔 tag，标记当前拥有行动权的玩家（即"当前回合玩家"）。该值由服务端在回合切换时写入客户端，客户端只读取不写入。

客户端通过 `Player.IsCurrentPlayer()` 方法封装对此 tag 的访问，用于判断该玩家是否是当前行动方。在多种 UI 交互中被检查——取消预扣法力水晶、回合切换回调刷新 UI 状态、以及触发当前玩家法力水晶变更通知等场景。

dbf 无记录——此 tag 为纯运行时 tag，不在卡牌静态数据中定义。

## 代码引用

### Player.cs -- IsCurrentPlayer（行 343-350）

```csharp
public bool IsCurrentPlayer()
{
    bool result;
    if (GameState.Get().GetGameEntity().OverwriteCurrentPlayer(this, out result))
    {
        return result;
    }
    return base.HasTag(GAME_TAG.CURRENT_PLAYER);
}
```

`IsCurrentPlayer()` 是客户端判断当前玩家的主要入口。逻辑：先检查 GameEntity 是否覆写了当前玩家判定（OverrideCurrentPlayer），若有覆写则使用覆写结果；否则直接读取 CURRENT_PLAYER tag 布尔值。HasTag 调用是默认路径，OverrideCurrentPlayer 是异常/特殊模式下的兜底。

### Player.cs -- OnTagChanged 处理（行 1087-1101）

```csharp
if (tag <= GAME_TAG.CURRENT_PLAYER)
{
    if (tag != GAME_TAG.PLAYSTATE)
    {
        if (tag != GAME_TAG.CURRENT_PLAYER)
        {
            return;
        }
        if (change.newValue != 1 || !GameState.Get().IsLocalSidePlayerTurn())
        {
            return;
        }
        ManaCrystalMgr.Get().OnCurrentPlayerChanged();
        this.m_queuedSpentMana = 0;
        if (GameState.Get().IsMainPhase())
        {
```

当 CURRENT_PLAYER tag 值变更为 1 且是本地玩家回合计时，触发 `ManaCrystalMgr.OnCurrentPlayerChanged()` 刷新法力水晶 UI，并清零已排队的法力消耗。这是回合切换时客户端 UI 更新的核心路径。

### Card.cs -- 取消预扣法力（行 1191-1203）

```csharp
if (!player.IsFriendlySide())
{
    return;
}
if (!player.HasTag(GAME_TAG.CURRENT_PLAYER))
{
    return;
}
if (!this.m_mousedOver)
{
    if (!this.m_entity.IsBattlegroundTrinket())
    {
        player.CancelAllProposedMana(this.m_entity);
    }
```

在卡牌交互中，检查当前玩家是否为友方且拥有行动权（CURRENT_PLAYER 为真），若不是则跳过。用于控制"取消预扣法力"这一 UI 操作仅对当前玩家的卡牌生效。

### GameState.cs -- PreprocessTagChange（行 1507）

```csharp
else if (tag != GAME_TAG.CURRENT_PLAYER)
{
    if (tag == GAME_TAG.BACON_COMBAT_DAMAGE_CAP)
    {
        this.OnDamageCapChanged(change.oldValue, change.newValue);
        return;
    }
```

在 GameState 的 tag 变更预处理中，CURRENT_PLAYER 作为分支条件出现：当变更的 tag 属于 PLAYSTATE/TURN 范围之后、且不是 CURRENT_PLAYER 时，继续检查其他特定 tag。此处的 CURRENT_PLAYER 是作为条件分支的排除项（不是 CURRENT_PLAYER 才继续往下检查），CURRENT_PLAYER 自身的处理在 Player.OnTagChanged 中完成。

## 值语义

| 值 | 含义 |
|----|------|
| 1（HasTag 为真） | 该玩家是当前回合玩家 |
| 0 或无此 tag | 该玩家不是当前回合玩家 |

类型：布尔型。写入方由服务端控制。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYSTATE | 17 | 同属 OnTagChanged 处理链中的 tag；GameState.PreprocessTagChange 在同一个 switch-like 分支中处理 PLAYSTATE、TURN 和 CURRENT_PLAYER |
| TURN | 20 | 同属 OnTagChanged 处理链，回合数与当前玩家切换同步发生 |
| TIMEOUT | 7 | TurnTimer 从当前玩家读取 TIMEOUT 值；CURRENT_PLAYER 决定了哪个玩家的 TIMEOUT 生效 |

## dbf 数据

无 dbf 记录——纯运行时 tag，由服务端在回合切换时写入。
