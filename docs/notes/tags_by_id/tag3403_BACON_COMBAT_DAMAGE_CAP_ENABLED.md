# BACON_COMBAT_DAMAGE_CAP_ENABLED (3403)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards
> Blue circle 客户端可验证

## 机制

此 tag 控制酒馆战棋（Battlegrounds）中战斗伤害上限是否启用。在酒馆战棋中，对玩家造成的伤害有上限机制（如 15 点封顶）。这个 tag 是开关——值为 1 时启用伤害上限，为 0 时关闭。

客户端消费在三个点：

1. **`GameEntity.OnRealTimeTagChanged()`**（行 668）：当此 tag 变更时，调用 `SetRealtimeBaconDamageCapEnabled()` 实时更新伤害上限状态。TURN tag 变更也在同一方法中处理，说明这是一个"实时"tag 变更通道。

2. **`GameEntity.OnTagChanged()`**（行 742）：在普通 tag 变更处理中，检测到此 tag 变更时调用 `PlayerLeaderboardManager.Get().UpdateDamageCap()`，触发排行榜 UI 更新。

3. **`PlayerLeaderboardManager.UpdateDamageCapFX()`**（行 620）：读取此 tag 的当前值来判定是否启用伤害上限特效（`m_leaderboardDamageCapFX` spell）。

值在 dbf 中无记录——纯运行时 tag，值由服务端在酒馆战棋对局中动态设置（推测根据游戏阶段或规则设置）。

### 值的来源

dbf 无记录。推测服务端在酒馆战棋对局中动态设置此 tag 的值，客户端通过 tag 变更回调接收。

### 生命周期

对局中由服务端动态设置。客户端通过 `OnRealTimeTagChanged` 和 `OnTagChanged` 两个回调接收变更并响应——前者处理实时更新（与 TURN 并列），后者触发 UI 特效更新。

## 代码引用

### GameEntity.cs — `OnRealTimeTagChanged()`（行：661-674）

```csharp
if (tag == GAME_TAG.TURN)
{
    this.SetRealTimeTurn(change.Value);
    EndTurnButton.Get().OnTurnChanged();
    GameState.Get().UpdateOptionHighlights();
    return;
}
if (tag != GAME_TAG.BACON_COMBAT_DAMAGE_CAP_ENABLED)
{
    return;
}
base.SetRealtimeBaconDamageCapEnabled(change.Value);
return;
```

此方法处理实时 tag 变更。TURN 和 BACON_COMBAT_DAMAGE_CAP_ENABLED 是两个被特殊处理的 tag——其他 tag 直接返回。变更发生时调用 `SetRealtimeBaconDamageCapEnabled`。

### GameEntity.cs — `OnTagChanged()`（行：740-746）

```csharp
else if (tag != GAME_TAG.DECK_SWAP_ACTIVE)
{
    if (tag == GAME_TAG.BACON_COMBAT_DAMAGE_CAP_ENABLED)
    {
        PlayerLeaderboardManager.Get().UpdateDamageCap();
        return;
    }
    if (tag != GAME_TAG.BACON_ALT_TAVERN_IN_PROGRESS)
```

普通 tag 变更通道。检测到 BACON_COMBAT_DAMAGE_CAP_ENABLED 变更时通知排行榜管理器更新伤害上限显示。

### PlayerLeaderboardManager.cs — `UpdateDamageCapFX()`（行：612-635）

```csharp
public IEnumerator UpdateDamageCapFX(int oldValue = -1, int newValue = -1, bool forceUpdate = false)
{
    GameEntity gameEntity = GameState.Get().GetGameEntity();
    if (GameState.Get() == null || gameEntity == null)
    {
        Debug.Log("[PlayerLeaderboardManager::UpdateDamageCapFX] - Game State/Game Entity is null");
        yield return null;
    }
    bool enabled = GameState.Get().GetGameEntity().HasTag(GAME_TAG.BACON_COMBAT_DAMAGE_CAP_ENABLED);
    Spell damageCapSpell = Board.Get().m_leaderboardDamageCapFX;
    if (!this.m_isLeaderboardDamageCapFXActive)
    {
        if (damageCapSpell != null)
        {
            this.m_wasLeaderboardDamageCapFXActive = false;
            while (gameEntity.IsInBattlegroundsCombatPhase() || gameEntity.IsStateChangePopupVisible())
            {
                yield return new WaitForSeconds(0.1f);
            }
            SpellUtils.ActivateDeathIfNecessary(damageCapSpell);
        }
```

读取 BACON_COMBAT_DAMAGE_CAP_ENABLED 的 Boolean 值来控制伤害上限相关视觉特效（`m_leaderboardDamageCapFX`）的播放/关闭。在战斗阶段或弹窗可见时等待。

### GAME_TAG.cs — 枚举定义（行：71）

```csharp
BACON_COMBAT_DAMAGE_CAP_ENABLED = 3403,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TURN | 20 | 同一 `OnRealTimeTagChanged()` 方法中并列处理的实时 tag |
| DECK_SWAP_ACTIVE | 2929 | 同一 `OnTagChanged()` 方法中相邻的检查条件 |
| BACON_ALT_TAVERN_IN_PROGRESS | 4451 | `OnTagChanged()` 中紧随其后的酒馆战棋相关 tag |

## 值语义

**类型**：布尔（从代码推断——`HasTag` 检查返回 bool，值作为开关控制启用/关闭）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 伤害上限关闭 |
| 1 | 伤害上限启用 |

### dbf 记录

无 dbf 记录——纯运行时 tag，值由服务端动态设置。
