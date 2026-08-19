# BACON_MUKLA_BANANA_SPAWN_COUNT (1629)

> **Tier 1** 🟡 部分可见 | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

此 tag 是酒馆战棋中 Mukla 英雄的香蕉生成计数标记。客户端通过 `OnRealTimeTagChanged` 监听该 tag 的变化——当香蕉生成数量变更且不在战斗阶段时，向玩家排行榜发送 BANANA 事件通知，触发对应的 UI 提示动画。从现有客户端代码看，此 tag 的消费代码仅做事件通知——tag 值的写入和香蕉的实际生成逻辑由服务端控制。是否在其他客户端路径中有更多消费，在现有引用范围内未发现。

## 代码引用

### Entity.cs — `OnRealTimeTagChanged()`（行：324-343）
```csharp
else if (tag <= GAME_TAG.DECK_ACTION_COST)
{
    if (tag != GAME_TAG.BACON_MUKLA_BANANA_SPAWN_COUNT)
    {
        if (tag != GAME_TAG.DECK_ACTION_COST)
        {
            return;
        }
        this.SetRealTimeDeckActionCost(change.Value);
        return;
    }
    else
    {
        if (!this.GetRealTimeBaconCombatPhaseHero())
        {
            PlayerLeaderboardManager.Get().NotifyPlayerTileEvent(
                base.GetTag(GAME_TAG.PLAYER_ID),
                PlayerLeaderboardManager.PlayerTileEvent.BANANA,
                true);
            return;
        }
        return;
    }
}
```

在 `OnRealTimeTagChanged` 的 tag 分发链中，`BACON_MUKLA_BANANA_SPAWN_COUNT` 被用作条件判断标记——匹配时向 PlayerLeaderboardManager 发送 `BANANA` tile 事件（仅在非战斗阶段）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DECK_ACTION_COST | 1599 | 同属 OnRealTimeTagChanged 相邻分支——两个 tag 在同一个 `else if` 块内并列处理 |
| PLAYER_ID | 30 | 发送 BANANA 通知时需要读取 PLAYER_ID 定位排行榜玩家条目 |
| PLAYER_TECH_LEVEL | 1836 | 同属 OnRealTimeTagChanged 链中的相邻战棋 tag——TECH_LEVEL 变化时发送 TECH_LEVEL 通知，模式一致 |

## 值语义

**类型**：整数

推测为香蕉生成计数。客户端代码仅检查 tag 是否变化以触发通知，不读取具体值——无法从客户端代码确定值是增量还是累计总数，具体语义由服务端定义。BANANA tile 事件的具体 UI 表现（弹窗/图标/数字变化）未在 Entity.cs 的此段代码中展示——属于 PlayerLeaderboardManager 内部实现。
