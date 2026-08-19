# BACON_MAX_PLAYER_TECH_LEVEL (1494)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 存储在酒馆战棋玩家实体（Player）上，表示该玩家当前对局中的最高酒馆等级上限。客户端在 `TeammateGameModeButtonViewer.GetMaxTechLevel()` 中从友好方玩家实体读取此值，作为 UI 上最高可升级酒馆等级的显示依据。当无法获取游戏状态或友好方玩家时，默认返回 6（酒馆战棋标准最高等级）。

同一文件中，`IsTechLeveLDisabled()` 方法检查 `BACON_NO_TIER_UP_BUTTON` 来决定升级按钮是否禁用——与最高等级限制配合，共同控制玩家的升级行为。

推测由服务端根据对局规则（如特定英雄技能、异常模式）设置，可能覆盖默认的 6 级上限。tag 的生命周期（是否在整局中保持不变、是否会随对局进程调整）客户端代码无法确认——`GetMaxTechLevel()` 只有一次 GetTag 读取，无写入或变化监听。

## 代码引用

### TeammateGameModeButtonViewer.cs — `GetMaxTechLevel()`（行：399-406）

```csharp
private int GetMaxTechLevel()
{
    if (GameState.Get() == null || GameState.Get().GetFriendlySidePlayer() == null)
    {
        return 6;
    }
    return GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.BACON_MAX_PLAYER_TECH_LEVEL);
}
```

该函数从玩家实体读取最高科技等级。当无法获取游戏状态或玩家实体时回退到默认值 6。

### TeammateGameModeButtonViewer.cs — `IsTechLeveLDisabled()`（行：409-412）

```csharp
private bool IsTechLeveLDisabled()
{
    return GameState.Get() != null && GameState.Get().GetGameEntity() != null && GameState.Get().GetGameEntity().HasTag(GAME_TAG.BACON_NO_TIER_UP_BUTTON);
}
```

检查全局 GameEntity 上的 `BACON_NO_TIER_UP_BUTTON` tag 来判断升级按钮是否应禁用。

### GAME_TAG.cs — 枚举定义（行：311）

```csharp
BACON_MAX_PLAYER_TECH_LEVEL = 1494,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_NO_TIER_UP_BUTTON | 3220 | 同一文件中，控制升级按钮是否禁用——与最高等级限制配合使用 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 未设置，UI 回退到默认值 6 |
| 1-6 | 玩家的最高酒馆等级上限（标准为 6） |

dbf 无记录——纯运行时 tag，存储在 Player 实体上。推测由服务端按对局规则设置。对局中是否会变化，客户端代码无法确认。
