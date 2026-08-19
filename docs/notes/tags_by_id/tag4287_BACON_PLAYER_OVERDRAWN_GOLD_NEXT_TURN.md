# BACON_PLAYER_OVERDRAWN_GOLD_NEXT_TURN (4287)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: GetTag, 2 files, 2 call sites | depth: standard
> `_classify.py` → dbf: 0 records () | card_tag: 0 cards
> dbf_richness: sparse — dbf 无记录，纯运行时 tag

## 机制

此 tag 记录酒馆战棋玩家因超支（overdrawn）而下回合将被扣减的金币数。与 `BACON_PLAYER_EXTRA_GOLD_NEXT_TURN` 配对——实际下回合额外金币 = 额外金币 - 超支金币。

超支机制推测为：当玩家在当前回合花费超出可用金币时（如通过某些效果预支），差额记录到此 tag，在下回合结算时从额外金币中扣除。客户端仅读取，不写入。

### 值的来源

运行时整数，由服务端维护。

### 生命周期

当回合超支时服务端写入，下回合结算后清零或重置。客户端不修改。

## 代码引用

### Player.cs — `GetExtraResourceNextTurn()`（行 605）

```csharp
public int GetExtraResourceNextTurn()
{
    return base.GetTag(GAME_TAG.BACON_PLAYER_EXTRA_GOLD_NEXT_TURN) - base.GetTag(GAME_TAG.BACON_PLAYER_OVERDRAWN_GOLD_NEXT_TURN);
}
```

作为减数参与下回合净额计算。

### PlayerEnchantmentWidget.cs — `UpdateValText()`（行 70）

```csharp
case PlayerEnchantmentType.EXTRA_RESOURCE_NEXT_TURN:
{
    int val = this.m_player.GetTag(GAME_TAG.BACON_PLAYER_EXTRA_GOLD_NEXT_TURN) - this.m_player.GetTag(GAME_TAG.BACON_PLAYER_OVERDRAWN_GOLD_NEXT_TURN);
    this.m_textMesh.Text = val.ToString();
    this.m_val = val;
    return;
}
```

在 widget 中与 EXTRA_GOLD 同时读取——差值为正表示净增益，为负或零表示无额外金币。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PLAYER_EXTRA_GOLD_NEXT_TURN | 4286 | 同一表达式中的被减数——两者差值才是净额 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无超支扣减 |
| N | 下回合将从额外金币中扣减 N |
