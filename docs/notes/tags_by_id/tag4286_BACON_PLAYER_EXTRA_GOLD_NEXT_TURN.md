# BACON_PLAYER_EXTRA_GOLD_NEXT_TURN (4286)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: GetTag, 2 files, 3 call sites | depth: standard
> `_classify.py` → dbf: 0 records () | card_tag: 0 cards
> dbf_richness: sparse — dbf 无记录，纯运行时 tag

## 机制

此 tag 记录酒馆战棋玩家下回合将获得的额外金币数。与 `BACON_PLAYER_OVERDRAWN_GOLD_NEXT_TURN` 配对使用——实际下回合额外金币 = `BACON_PLAYER_EXTRA_GOLD_NEXT_TURN` - `BACON_PLAYER_OVERDRAWN_GOLD_NEXT_TURN`。

客户端在 `Player.GetExtraResourceNextTurn()` 中计算净额，在 `PlayerEnchantmentWidget` 的 `EXTRA_RESOURCE_NEXT_TURN` 类型中显示为 UI 数值。Player 的 OnTagChanged 中此 tag 的变化触发 `PlayerEnchantmentMgr.UpdateWidgets()` 刷新。

写入方由服务端控制——客户端仅读取消费。

### 值的来源

运行时整数，由服务端维护（推测由酒馆战棋英雄技能/饰品效果写入）。

### 生命周期

每个回合由服务端结算更新。客户端在每个回合初读取以显示额外金币预览。

## 代码引用

### Player.cs — `GetExtraResourceNextTurn()`（行 605）

```csharp
public int GetExtraResourceNextTurn()
{
    return base.GetTag(GAME_TAG.BACON_PLAYER_EXTRA_GOLD_NEXT_TURN) - base.GetTag(GAME_TAG.BACON_PLAYER_OVERDRAWN_GOLD_NEXT_TURN);
}
```

计算下回合净额：额外金币减去超支金币。两个 tag 在同一条语句中读取并求差。

### Player.cs — OnTagChanged handler（行 1411）

```csharp
else if (tag != GAME_TAG.PET_VARIANT_ID)
{
    if (tag - GAME_TAG.BACON_PLAYER_EXTRA_GOLD_NEXT_TURN > 1)
    {
        return;
    }
    goto IL_267;
}
GameState.Get().UpdateCornerReplacements();
```

在 Player 的 OnTagChanged 处理中，此 tag 的变化（包括关联的 OVERDRAWN）触发 UI 刷新。`tag - GAME_TAG.BACON_PLAYER_EXTRA_GOLD_NEXT_TURN > 1` 的范围检查覆盖了 `EXTRA_GOLD` (0) 和 `OVERDRAWN_GOLD` (1) 两个 tag——变化时 goto `IL_267` 进入 widget 更新路径。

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

在 PlayerEnchantmentWidget 中，`EXTRA_RESOURCE_NEXT_TURN` 类型的 widget 读取两个 tag 计算净额并显示。与 `Player.GetExtraResourceNextTurn()` 使用了相同的计算公式。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PLAYER_OVERDRAWN_GOLD_NEXT_TURN | 4287 | 同一表达式中的减数——两者差值才是净额 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 下回合无额外金币 |
| N | 下回合额外获得 N 金币（减去 OVERDRAWN 后为实际值） |
