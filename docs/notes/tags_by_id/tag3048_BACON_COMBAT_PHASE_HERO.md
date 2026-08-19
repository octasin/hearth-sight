# BACON_COMBAT_PHASE_HERO (3048)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

BACON_COMBAT_PHASE_HERO 是酒馆战棋中标记实体处于战斗阶段的布尔 tag。当一个实体（英雄）正在参与酒馆战棋的战斗阶段时，服务端将此 tag 的值设为 > 0。客户端消费此 tag 的核心逻辑在 `Entity.SetRealTimeBaconCombatPhaseHero()` 中——它将 tag 值转换为布尔属性 `m_realTimeBaconCombatPhaseHero = (value > 0)`。

该布尔属性在 Entity 类中被广泛读取（通过 `GetRealTimeBaconCombatPhaseHero()`），用于**在战斗阶段抑制玩家面板 UI 更新**。具体包括：

- 科技等级更新通知的抑制（行 289）
- 三连（TRIPLE）通知的抑制（行 316）
- 英雄技能面板更新的抑制（行 1032）
- 卡牌 buff 面板更新的抑制（行 337、368、1156）

核心行为模式是：`if (!this.GetRealTimeBaconCombatPhaseHero())` → 发送 PlayerLeaderboardManager 通知。即战斗阶段中（返回 true 时）跳过 UI 刷新，战斗结束后（返回 false 时）恢复正常的 UI 更新。

tag 值的写入由服务端在进入/退出战斗阶段时控制。客户端通过两处代码路径接收值变化：OnTagChanged 实时回调和批量数据加载。

## 代码引用

### Entity.cs — `SetRealTimeBaconCombatPhaseHero()` / `GetRealTimeBaconCombatPhaseHero()`（行：3043-3052）

```csharp
public void SetRealTimeBaconCombatPhaseHero(int value)
{
    this.m_realTimeBaconCombatPhaseHero = (value > 0);
}

public bool GetRealTimeBaconCombatPhaseHero()
{
    return this.m_realTimeBaconCombatPhaseHero;
}
```

核心转换逻辑：tag 值 > 0 → 布尔 true（处于战斗阶段），值 ≤ 0 → false（非战斗阶段）。

### Entity.cs — OnTagChanged 回调（行：429-432）

```csharp
if (tag == GAME_TAG.BACON_COMBAT_PHASE_HERO)
{
    this.SetRealTimeBaconCombatPhaseHero(change.Value);
    return;
}
```

tag 值变化时实时更新 `m_realTimeBaconCombatPhaseHero`。

### Entity.cs — 批量 tag 加载（行：2985-2988）

```csharp
if (name == GAME_TAG.BACON_COMBAT_PHASE_HERO)
{
    this.SetRealTimeBaconCombatPhaseHero(tag.Value);
    continue;
}
```

实体首次加载时，在遍历所有 tag 的循环中初始化该属性。

### 关联代码 — UI 更新抑制（代表性消费点）

```csharp
// 行 289：科技等级更新抑制
PlayerLeaderboardManager.Get().NotifyPlayerTileEvent(tag2,
    PlayerLeaderboardManager.PlayerTileEvent.TECH_LEVEL,
    !this.GetRealTimeBaconCombatPhaseHero());

// 行 316：三连通知抑制
if (change.Value != 0 && !this.GetRealTimeBaconCombatPhaseHero())
{
    PlayerLeaderboardManager.Get().NotifyPlayerTileEvent(...);

// 行 1032：英雄技能面板抑制
if (playerLeaderboardManager != null && playerLeaderboardManager.IsEnabled()
    && !this.GetRealTimeBaconCombatPhaseHero())
{
    playerLeaderboardManager.UpdatePlayerTileHeroPower(this, change.newValue);
```

以上三处展示了 `GetRealTimeBaconCombatPhaseHero()` 在 6 个调用点中的代表性模式：战斗阶段中（返回 true）跳过 PlayerLeaderboardManager 的 UI 更新通知。

### GAME_TAG.cs — 枚举定义（行：475）

```csharp
BACON_COMBAT_PHASE_HERO = 3048,
```

## 值语义

**类型**：数值，但客户端仅做布尔化处理

| 值 | 含义 |
|----|------|
| ≤ 0 | 非战斗阶段——UI 更新正常触发 |
| > 0 | 处于战斗阶段——抑制玩家面板 UI 更新 |

代码逻辑 `(value > 0)` 表明 tag 值可能有多档（非 0 即战斗阶段），但具体数值的含义客户端未区分。dbf 无记录。

## dbf 数据

dbf 无记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_TECH_LEVEL | — | 科技等级变化时，GetRealTimeBaconCombatPhaseHero() 决定是否通知 UI（行 285-289） |
| BACON_TRIPLE_HAPPENED | — | 三连发生时，GetRealTimeBaconCombatPhaseHero() 决定是否通知 UI（行 316） |
| HERO_POWER | — | 英雄技能变化时，GetRealTimeBaconCombatPhaseHero() 抑制面板更新（行 1032） |
