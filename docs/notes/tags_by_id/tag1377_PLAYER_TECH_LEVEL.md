> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 6 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

# PLAYER_TECH_LEVEL (1377)

## 机制

这是一个运行时 tag，存储在 Player 实体上，表示酒馆战棋（Battlegrounds）中玩家的当前科技等级。科技等级决定了玩家在酒馆中能招募到的随从的等级上限。

客户端代码在以下场景使用此 tag：

1. **tag 变化响应**：`Entity.OnTagChanged()` 和 `Entity.OnTagsChanged()` 中，当 PLAYER_TECH_LEVEL 发生变化时，调用 `SetRealTimePlayerTechLevel()` 更新客户端的实时科技等级缓存，并通知排行榜（PlayerLeaderboardManager）刷新科技等级显示。
2. **致命伤害计算**：`TB_BaconShop.PlayVOIfLethal()` 中使用玩家科技等级（PLAYER_TECH_LEVEL）加上随从科技等级之和，与当前防御值比较，判断是否触发致命语音。
3. **UI 显示**：`TB_BaconShop.GetTechLevelInt()` 是一个便捷方法，返回己方玩家的科技等级，供 UI 层使用。

### 值的来源

值由服务端在对局中动态设置（玩家升级酒馆时更新）。客户端代码中未发现 SetTag 写入此 tag——客户端仅读取。dbf 中无此 tag 的记录（纯运行时 tag，值来自对局状态而非静态配置）。

### 生命周期

在对局中动态变化——玩家每次升级酒馆时，服务端更新 PLAYER_TECH_LEVEL 为新等级。客户端通过 OnTagChanged/OnTagsChanged 响应变化，更新 UI 显示。

## 代码引用

### Entity.cs — `OnTagChanged()`（行：277-289）
```csharp
if (tag <= GAME_TAG.PLAYER_TECH_LEVEL)
{
    if (tag != GAME_TAG.PLAYER_LEADERBOARD_PLACE)
    {
        if (tag != GAME_TAG.PLAYER_TECH_LEVEL)
        {
            return;
        }
        int tag2 = base.GetTag(GAME_TAG.PLAYER_ID);
        if (tag2 != 0 && change.Value != 0)
        {
            this.SetRealTimePlayerTechLevel(change.Value);
            PlayerLeaderboardManager.Get().NotifyPlayerTileEvent(tag2, PlayerLeaderboardManager.PlayerTileEvent.TECH_LEVEL, !this.GetRealTimeBaconCombatPhaseHero());
```
当 PLAYER_TECH_LEVEL tag 变化时，获取当前玩家的 PLAYER_ID，调用 SetRealTimePlayerTechLevel 更新实时科技等级，并通知排行榜刷新该玩家的科技等级图标。

### Entity.cs — `OnTagsChanged()`（行：2923-2940）
```csharp
if (name <= GAME_TAG.PLAYER_TECH_LEVEL)
{
    if (name == GAME_TAG.ATTACKABLE_BY_RUSH) { ... }
    if (name == GAME_TAG.PLAYER_LEADERBOARD_PLACE) { ... }
    if (name != GAME_TAG.PLAYER_TECH_LEVEL)
    {
        continue;
    }
    this.SetRealTimePlayerTechLevel(tag.Value);
    continue;
}
```
在批量 tag 变化处理中（OnTagsChanged），同样检测 PLAYER_TECH_LEVEL 变化并更新实时缓存。

### TB_BaconShop.cs — `PlayVOIfLethal()`（行：1669）
```csharp
int num = player.GetTag(GAME_TAG.PLAYER_TECH_LEVEL) + this.GetPlayerCombinedMinionsTechLevel(player);
int tag = GameState.Get().GetGameEntity().GetTag(GAME_TAG.BACON_COMBAT_DAMAGE_CAP);
if (tag != 0 && num > tag && GameState.Get().GetGameEntity().GetRealtimeBaconDamageCapEnabled())
{
    num = tag;
}
if (num >= defense)
```
计算致命伤害时，将玩家的科技等级和其场上随从科技等级之和（`GetPlayerCombinedMinionsTechLevel`）与防御值比较。如果有伤害上限（BACON_COMBAT_DAMAGE_CAP），则伤害取上限值。

### TB_BaconShop.cs — `GetTechLevelInt()`（行：2478）
```csharp
private int GetTechLevelInt()
{
    if (GameState.Get() == null || GameState.Get().GetFriendlySidePlayer() == null)
    {
        return 0;
    }
    return GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.PLAYER_TECH_LEVEL);
}
```
便捷方法，返回己方玩家的 PLAYER_TECH_LEVEL 值。用于 UI 层获取当前科技等级。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TECH_LEVEL | 1440 | 随从个体的科技等级；与 PLAYER_TECH_LEVEL 配合——玩家的科技等级决定能招募的随从的 TECH_LEVEL 上限 |
| PLAYER_LEADERBOARD_PLACE | 1373 | 同为 Player 实体的排行榜 tag，在 OnTagChanged 中并列处理 |
| BACON_COMBAT_DAMAGE_CAP | 2214 | 酒馆战斗伤害上限；在 PlayVOIfLethal 中与 PLAYER_TECH_LEVEL 联合判断 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 1-7 | 酒馆科技等级（1 为最低，7 为最高） |

值语义基于酒馆战棋游戏规则推断——酒馆等级范围通常为 1 到 6（或更高），代码中仅在设置实时科技等级和排行榜通知中使用，值直接代表科技等级数。
