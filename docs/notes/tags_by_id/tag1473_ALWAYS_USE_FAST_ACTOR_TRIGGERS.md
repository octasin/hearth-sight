# ALWAYS_USE_FAST_ACTOR_TRIGGERS (1473)

## 机制

控制当前游戏是否使用快速 actor 触发器模式。当 GameEntity 上设置了此 tag 时，客户端的 `IsUsingFastActorTriggers()` 返回 true，采用快速模式处理 actor 触发器。

该机制同时有一个运行时布尔值 `m_usingFastActorTriggers`（通过 `SetUsingFastActorTriggers(bool)` 设置）作为后备——即使 GameEntity 没有此 tag，代码也可以通过此布尔值单独开启快速触发模式。

### 值的来源

待确认。当前 dbf 中无任何卡牌设置此 tag（CARD_TAG 记录数为 0）。可能由服务端在特定游戏模式下动态设置，或仅在某些 GameEntity 的 power 脚本中赋值。

### 生命周期

在 `GameState.IsUsingFastActorTriggers()` 中读取。检查 GameEntity 是否持有此 tag；如果有则使用快速触发模式。此外，客户端内部 `m_usingFastActorTriggers` 布尔值可被 `SetUsingFastActorTriggers(bool)` 动态覆盖，作为独立于 tag 的运行时开关。

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索 `ALWAYS_USE_FAST_ACTOR_TRIGGERS` / `= 1473`，客户端仅找到 `GameState.cs` 一处消费端引用（`HasTag`）+ 一处写入（`SetUsingFastActorTriggers`，写入的是运行时布尔值而非 tag 本身）。

## 代码引用

### GameState.cs — `IsUsingFastActorTriggers()`（行：1277-1281）

```csharp
public bool IsUsingFastActorTriggers()
{
    GameEntity gameEntity = this.GetGameEntity();
    return (gameEntity != null && gameEntity.HasTag(GAME_TAG.ALWAYS_USE_FAST_ACTOR_TRIGGERS))
        || this.m_usingFastActorTriggers;
}
```

优先检查 GameEntity 上是否设置了此 tag；如有则直接返回 true。否则 fallback 到运行时布尔值 `m_usingFastActorTriggers`。

### GameState.cs — `SetUsingFastActorTriggers()`（行：1283-1286）

```csharp
public void SetUsingFastActorTriggers(bool enable)
{
    this.m_usingFastActorTriggers = enable;
}
```

提供运行时动态开关，独立于 tag 机制。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| 无 | - | 无已知关联 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 / 不存在 | 使用默认触发器模式 |
| 1 | 使用快速 actor 触发器模式 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 当前版本哪些 GameEntity 设置了此 tag | dbf 中无记录；可能由服务端动态设置或在特定游戏模式 power 脚本中赋值 | 无 |
| 2 | "快速 actor 触发器"与默认触发器在行为上的具体差异 | 客户端仅检查此 tag 作为开关，`IsUsingFastActorTriggers()` 方法的调用方（哪些系统查询此状态）未追踪 | 需追踪 `IsUsingFastActorTriggers()` 的调用方才能理解快速模式的完整影响范围 |
| 3 | 是否存在其他文件引用此 tag | 搜索范围：Assembly-CSharp 全量 4093 个 .cs 文件；仅找到 1 个消费端引用 | `_tag_usage_index.json` 中确认仅 1 个文件引用 |
