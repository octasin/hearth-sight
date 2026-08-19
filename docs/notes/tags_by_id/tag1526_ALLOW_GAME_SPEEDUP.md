# ALLOW_GAME_SPEEDUP (1526)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 设置在酒馆战棋的全局游戏实体（GameEntity）上，控制对局中是否允许游戏加速。客户端在 `TB_BaconShop.IsGameSpeedupConditionInEffect()` 中检查三个条件：(1) Gameplay 管理器存在；(2) GameEntity 有此 tag；(3) 当前游戏阶段为 2（`m_gamePhase == 2`，TB_BaconShop 的内部阶段变量，具体对应哪个游戏界面状态客户端代码未详细暴露）。三个条件全部满足时返回 true，由外部调用方据此启用加速行为。

写入方未在客户端代码中暴露，推测由服务端根据对局模式设置。dbf 无静态配置记录。对局中值是否会变化，客户端代码无法确认。

## 代码引用

### TB_BaconShop.cs — `IsGameSpeedupConditionInEffect()`（行：828-831）

```csharp
public override bool IsGameSpeedupConditionInEffect()
{
    return !(Gameplay.Get() == null) && GameState.Get() != null && GameState.Get().GetGameEntity() != null && GameState.Get().GetGameEntity().HasTag(GAME_TAG.ALLOW_GAME_SPEEDUP) && this.m_gamePhase == 2;
}
```

三个必要条件：(1) Gameplay 管理器可用；(2) GameEntity 有此 tag；(3) 当前游戏阶段为 2。全部满足才返回 true 启用加速。

### GAME_TAG.cs — 枚举定义（行：63）

```csharp
ALLOW_GAME_SPEEDUP = 1526,
```

## 关联 tag

无明确关联 tag——此 tag 在 `IsGameSpeedupConditionInEffect()` 中独立检查，不与其他 tag 联动。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不启用游戏加速 |
| 1 | 允许游戏加速（需同时满足阶段=2 的条件） |

dbf 无记录——纯运行时 tag，设置在 GameEntity 上。推测由服务端按对局模式设置。对局中是否会变化，客户端代码无法确认。
