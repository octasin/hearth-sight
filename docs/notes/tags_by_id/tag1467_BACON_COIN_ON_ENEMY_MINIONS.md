# BACON_COIN_ON_ENEMY_MINIONS (1467)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 设置在酒馆战棋的全局游戏实体（GameEntity）上，从名称推断用于控制"敌方随从上显示硬币"的视觉特性。客户端在两处消费此 tag，共同构成该视觉功能的两个层面：

1. **触发条件层**（`Entity.ShouldRestartStateSpellsOnChangeEntity()`）：当 GameEntity 有此 tag 且当前实体是敌方场上随从时，标记该实体在变更后需要重新播放状态法术——这是硬币视觉效果的触发入口。
2. **视觉配置层**（`TagVisualConfiguration.SHOULD_USE_COIN_ON_ENEMY_MINIONS`）：在 actor 视觉配置系统中，该条件判断是否应对敌方随从应用硬币视觉样式，驱动实际的渲染开关。

两处消费是同一功能的两层：条件层（何时触发）→ 配置层（如何渲染）。

同一 `ShouldRestartStateSpellsOnChangeEntity()` 方法中，`ELITE` tag 的变更也是触发状态法术重播的并列条件——两者通过 `||` 连接，但 ELITE 是单独随从的 tag（实体层级不同），与 BACON_COIN_ON_ENEMY_MINIONS（全局 GameEntity tag）在触发逻辑上并列可能是设计上的巧合。

写入方未在客户端代码中暴露，推测由服务端根据对局模式设置。tag 的生命周期（是否在整个对局中保持不变、是否会随回合推进而切换）客户端代码无法确认。

## 代码引用

### Entity.cs — `ShouldRestartStateSpellsOnChangeEntity()`（行：117-120）

```csharp
private bool ShouldRestartStateSpellsOnChangeEntity(Network.HistChangeEntity changeEntity)
{
    return (GameState.Get() != null && GameState.Get().GetGameEntity().HasTag(GAME_TAG.BACON_COIN_ON_ENEMY_MINIONS) && !this.IsControlledByFriendlySidePlayer() && base.IsMinion() && base.GetZone() == TAG_ZONE.PLAY) || this.IsTagChanged(changeEntity, GAME_TAG.ELITE);
}
```

该函数判断实体变更后是否需要重新播放状态法术。BACON_COIN_ON_ENEMY_MINIONS 的条件分支要求：全局 GameEntity 有此 tag + 当前实体非友方 + 是随从 + 在场上。ELITE tag 变更是并列触发条件（`||` 连接）。

### TagVisualConfiguration.cs — `SHOULD_USE_COIN_ON_ENEMY_MINIONS` 条件（行：628-630）

```csharp
case TagVisualActorCondition.SHOULD_USE_COIN_ON_ENEMY_MINIONS:
    flag = (actor != null && actor.GetEntity() != null && !actor.GetEntity().IsControlledByFriendlySidePlayer() && GameState.Get() != null && GameState.Get().GetGameEntity() != null && GameState.Get().GetGameEntity().HasTag(GAME_TAG.BACON_COIN_ON_ENEMY_MINIONS));
    break;
```

视觉配置系统中的条件判断：检查 actor 是否为敌方随从且全局 GameEntity 有此 tag，用于决定是否启用硬币视觉样式。

### GAME_TAG.cs — 枚举定义（行：1583）

```csharp
BACON_COIN_ON_ENEMY_MINIONS = 1467,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ELITE | 114 | `ShouldRestartStateSpellsOnChangeEntity()` 中通过 `\|\|` 并列触发，ELITE tag 变更同样触发状态法术重播 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不在敌方随从上显示硬币 |
| 1 | 在敌方随从上显示硬币 |

dbf 无记录——纯运行时 tag，设置在 GameEntity 上。推测由服务端按对局规则设置。对局中是否会变化，客户端代码无法确认。
