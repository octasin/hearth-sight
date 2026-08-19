# BACON_PLAYER_ENCHANTMENT_DISPLAY_ENABLED (4308)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: HasTag, 1 files, 1 call sites | depth: standard
> `_classify.py` → dbf: 0 records () | card_tag: 0 cards
> dbf_richness: sparse — dbf 无记录，纯运行时 tag

## 机制

此 tag 控制酒馆战棋中玩家附魔 widget（PlayerEnchantmentWidget）是否启用显示。设置在 GameEntity 上，作为全局开关——当此 tag 存在且为真时，PlayerEnchantmentWidget 的 `IsEnabledByGame()` 返回 true，widget 可以显示；否则 widget 被隐藏。

PlayerEnchantmentWidget 的 `ShouldShow()` 方法要求三个条件同时满足：widget 被启用（m_enabled）、数值有意义（IsValueMeaningful）、游戏允许显示（IsEnabledByGame）。此 tag 控制第三个条件。

### 值的来源

推测由服务端根据酒馆战棋对局类型/模式设置到 GameEntity 上。客户端仅读取消费。

### 生命周期

对局开始时设置，对局期间不变。客户端每次 widget 更新时检查。

## 代码引用

### PlayerEnchantmentWidget.cs — `IsEnabledByGame()`（行 153）

```csharp
private bool IsEnabledByGame()
{
    GameState gameState = GameState.Get();
    GameEntity gameEntity = ((gameState != null) ? gameState.GetGameEntity() : null) ?? null;
    return gameEntity == null || gameEntity.HasTag(GAME_TAG.BACON_PLAYER_ENCHANTMENT_DISPLAY_ENABLED);
}
```

安全获取 GameEntity，若 GameEntity 为空则默认启用（return true）；若 GameEntity 存在，则检查其是否有此 tag。此逻辑意味着仅当 GameEntity 明确存在且未设置此 tag 时 widget 才被禁用。

### PlayerEnchantmentWidget.cs — `ShouldShow()`（行 157）

```csharp
public bool ShouldShow()
{
    return this.m_enabled && this.IsValueMeaningful() && this.IsEnabledByGame();
}
```

widget 显示的三个条件之一。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PLAYER_EXTRA_GOLD_NEXT_TURN | 4286 | 同一 PlayerEnchantmentWidget 中 EXTRA_RESOURCE_NEXT_TURN 类型的数据源 |
| BACON_PLAYER_OVERDRAWN_GOLD_NEXT_TURN | 4287 | 同上，与 EXTRA_GOLD 配对 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 / 无此 tag | PlayerEnchantmentWidget 被禁用（当 GameEntity 存在时） |
| 1 | PlayerEnchantmentWidget 允许显示 |
