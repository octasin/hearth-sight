# ADDITIONAL_HERO_POWER_ENTITY_1 (4029)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag, HasTag）

## 机制

在英雄实体上存储**第一个附加英雄技能的实体 ID**（Entity ID）。此 tag 的值是一个实体引用——指向实际提供该英雄技能的游戏实体。它与 `ADDITIONAL_HERO_POWER_INDEX` (3919) 配合使用，支持多英雄技能系统。

当英雄实体拥有此 tag 时，客户端通过 `GameState.Get().GetEntity(tagValue)` 解析出实际的英雄技能实体。在 `PlayerLeaderboardPlayerOverlay.SetupAdditionalHeroPowers()` 中用于初始化计分板上的额外英雄技能显示。

此 tag 在 `Entity.OnTagChanged()` 中也触发 UI 更新——当值变化时，刷新玩家计分板以显示或隐藏附加英雄技能。

值的来源：此 tag 在客户端代码中仅被读取，写入方未在客户端代码中。值由服务端在英雄获得附加技能时设置。

### 生命周期

对局中由服务端动态设置。英雄获得附加技能时，此 tag 被写入对应的实体 ID。对局中可变。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `SetupAdditionalHeroPowers()`（行：933-935）

```csharp
global::Entity entity = null;
if (this.HeroEntity.HasTag(GAME_TAG.ADDITIONAL_HERO_POWER_ENTITY_1))
{
	entity = GameState.Get().GetEntity(this.HeroEntity.GetTag(GAME_TAG.ADDITIONAL_HERO_POWER_ENTITY_1));
}
```

从英雄实体读取此 tag 值，通过 `GameState.Get().GetEntity()` 解析为实际的技能实体引用，用于初始化附加英雄技能的计分板显示。

### Entity.cs — `OnTagChanged()`（行：1145, 1151）

在 Entity 的 tag 变更事件处理中，此 tag 的变化（tag <= ADDITIONAL_HERO_POWER_ENTITY_1 → tag == ADDITIONAL_HERO_POWER_ENTITY_1）触发 `PlayerLeaderboardManager` 刷新计分板上的英雄状态。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ADDITIONAL_HERO_POWER_INDEX | 3919 | 配对使用——ENTITY_1 指向实体，INDEX 给实体编索引号 |
| BACON_DONT_DISPLAY_HP_IN_LEADERBOARD_OR_STATS | - | 关联——设置后禁止在计分板上显示该附加技能 |

## 值语义

**类型**：引用（Entity ID）

| 值 | 含义 |
|----|------|
| 0 / 不存在 | 无附加英雄技能实体 |
| N (>0) | 指向 game state 中 ID 为 N 的实体，该实体为第一个附加英雄技能 |

值由服务端设置，dbf 无静态配置记录。
