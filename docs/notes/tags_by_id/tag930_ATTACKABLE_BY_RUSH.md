# ATTACKABLE_BY_RUSH (930)

## 机制

控制卡牌的"可被突袭攻击"视觉高亮状态。此 tag 在服务端设置后，客户端将其转换为 UI 状态——在战场上高亮标记可被突袭攻击的目标，帮助玩家识别突袭随从的合法攻击目标。

此 tag 是一个 **realtime tag**——服务端通过 `HistTagChange` 推送后，不在 Entity 的 tags 字典中常规存储，而是被 Entity 的 tag 变更处理器拦截，存入独立的 `m_realTimeAttackableByRush` 布尔字段。

消费端在 Card.cs 的卡牌状态更新逻辑中：
- 鼠标悬停时：若 `GetRealTimeAttackableByRush()` 为 true 且非 Launchpad，设置 actor 状态为 `CARD_ATTACKABLE_BY_RUSH_MOUSE_OVER`
- 未悬停时：同理设置状态为 `CARD_ATTACKABLE_BY_RUSH`

这使可被突袭攻击的卡牌在战场上显示特殊的高亮/边框效果。

CARD_TAG 中 0 条记录 —— 此 tag 不在卡牌数据中定义，由服务端运行时动态设置。

### 值的来源

服务端运行时设置。通过 `HistTagChange` 推送，客户端在 Entity 的 tag 变更处理中被拦截。不是 dbf 静态 tag。

### 生命周期

- **写入**：服务端通过 `HistTagChange` 推送，客户端 `SetRealTimeAttackableByRush` 写入布尔字段
- **读取**：`Card.cs` 在更新卡牌 actor 状态时调用 `GetRealTimeAttackableByRush()` 判断是否应用特殊高亮
- **变化**：对局期间可多次变化——随从被标记/取消标记

## 代码引用

### Entity.cs — tag 变更拦截（行：255-258 / 2925-2928）

```csharp
// 实时推送拦截
if (tag == GAME_TAG.ATTACKABLE_BY_RUSH)
{
    this.SetRealTimeAttackableByRush(change.Value);
    return;
}

// 批量加载拦截
if (name == GAME_TAG.ATTACKABLE_BY_RUSH)
{
    this.SetRealTimeAttackableByRush(tag.Value);
    continue;
}
```

两处拦截确保无论实时推送还是批量加载都正确设置布尔值。

### Entity.cs — Setter/Getter（行：3350-3358）

```csharp
public void SetRealTimeAttackableByRush(int value)
{
    this.m_realTimeAttackableByRush = (value > 0);
}
public bool GetRealTimeAttackableByRush()
{
    return this.m_realTimeAttackableByRush;
}
```

值以布尔形式存储（>0 为 true）。

### Card.cs — 视觉高亮消费端（行：5460-5489）

```csharp
if (this.m_mousedOver)
{
    if (this.m_entity.GetRealTimeAttackableByRush() && !this.m_entity.IsLaunchpad())
    {
        this.m_actor.SetActorState(ActorStateType.CARD_ATTACKABLE_BY_RUSH_MOUSE_OVER);
    }
    // ... (其他状态: TITAN_ABILITY, INTERACTABLE_ABILITY, LAUNCHPAD, PLAYABLE)
}
if (!this.m_mousedOver)
{
    if (this.m_entity.GetRealTimeAttackableByRush() && !this.m_entity.IsLaunchpad())
    {
        this.m_actor.SetActorState(ActorStateType.CARD_ATTACKABLE_BY_RUSH);
        return true;
    }
    // ...
}
```

卡牌 actor 状态更新逻辑。当实体被标记为"可被突袭攻击"时，设置专用的 actor 状态（`CARD_ATTACKABLE_BY_RUSH` / `CARD_ATTACKABLE_BY_RUSH_MOUSE_OVER`），在战场上显示特殊的高亮视觉效果。`IsLaunchpad()` 检查排除星舰发射台。

此消费端仅影响 UI 显示——实际的攻击目标合法性验证逻辑在客户端其他系统（可能为 targeting/GameState）中处理。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| RUSH | 791 | 机制关联——突袭随从的攻击目标需要此 tag 标记来显示视觉高亮（推断） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不显示"可被突袭攻击"的高亮（默认） |
| 1 | 在战场上高亮显示此实体可被突袭攻击 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 实际的攻击目标合法性判定在哪里——谁决定突袭随从"能还是不能"攻击此目标 | 客户端仅找到了 UI 高亮消费端（Card.cs 的 actor state）。目标合法性验证通常在服务端或 targeting 系统中 | Card.cs 的高亮是"结果展示"，不是"规则判定" |
| 2 | 服务端基于什么条件设置此 tag | 服务端逻辑不可得 | 推测某些卡牌效果或对局状态触发设置 |
| 3 | 是否仅在特定游戏模式中使用 | Entity 和 Card 均为通用类 | 可能是通用机制，但在 Battlegrounds 中更常见 |
