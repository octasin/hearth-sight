# LETTUCE_CONTROLLER (1653)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

在佣兵战纪（Lettuce/Mercenaries）模式中，存储佣兵随从的控制方玩家 ID。客户端有三处消费点：

1. **跳过入场过渡**：`Card.cs` 的 `Check_DeckToPlay()` 方法中，若实体是随从且拥有此 tag，则跳过 Deck→Play 区域的入场过渡动画处理（`flag = true` 即跳过）。佣兵随从未经历标准的手牌→战场流程，因此不需要标准入场特效。

2. **跳过离场过渡**：`Card.cs` 的 `OnActorChanged()` 方法中，类似地设置 `flag4 = true` 用于判断是否跳过退场动画处理。

3. **输入归属判定**：`InputManager.cs` 在处理佣兵模式点击事件时，读取点击实体的 LETTUCE_CONTROLLER 值并与本地玩家的 `PlayerId` 比较。仅当值匹配时，才允许该玩家操作该佣兵随从（移动、攻击等）。

### 值的来源

此 tag 无 dbf 记录。推测由服务端在佣兵模式对局中随佣兵实体一起设置，值等于控制方玩家的 ID。写入方未在客户端代码中。

### 生命周期

推测在佣兵实体进入战场时设置，对局中可能随控制权转移而更新。客户端仅读取。

## 代码引用

### Card.cs — `Check_DeckToPlay()`（行：7367-7375）

```csharp
private bool Check_DeckToPlay(Actor oldActor, ref bool transitionHandled)
{
    bool flag = this.m_entity.IsMinion() && this.m_entity.HasTag(GAME_TAG.LETTUCE_CONTROLLER);
    if (this.m_prevZone is ZoneDeck && this.m_zone is ZonePlay && !flag)
    {
        if (oldActor != null)
        {
            oldActor.Destroy();
        }
        // ... 标准入场过渡逻辑
    }
}
```

佣兵随从跳过 Deck→Play 入场过渡动画。`flag` 为 true 时跳过标准流程。

### Card.cs — `OnActorChanged()`（行：7591-7597）

```csharp
private void OnActorChanged(Actor oldActor)
{
    this.HideTooltip();
    bool flag = false;
    bool flag2 = GameState.Get().IsGameCreating();
    bool flag3 = GameState.Get().IsGameReseting();
    bool flag4 = this.m_entity.IsMinion() && this.m_entity.HasTag(GAME_TAG.LETTUCE_CONTROLLER);
    // ...
}
```

在 Actor 变更处理中识别佣兵随从（flag4），影响后续的退场动画流程。

### InputManager.cs — 佣兵点击归属检查（行：3311-3315）

```csharp
int tag = clickedEntity.GetTag(GAME_TAG.LETTUCE_CONTROLLER);
if ((mouseButtonUp || this.m_dragging) && wasMouseDownTarget
    && tag != 0 && tag == this.m_gameState.GetLocalSidePlayer().GetPlayerId())
{
    if (clickedEntity.IsMinion())
    {
        // 允许操作该佣兵随从
    }
}
```

读取 LETTUCE_CONTROLLER 值与本地玩家 ID 比较。只有控制方玩家才能操作该佣兵随从。

### GAME_TAG.cs — 枚举定义（行：2027）

```csharp
LETTUCE_CONTROLLER = 1653,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_ABILITY_OWNER | 1654 | 同属佣兵模式系列——Entity.cs OnTagChanged 中与 LETTUCE_CONTROLLER 相邻处理 |

## 值语义

**类型**：数值（player ID）

| 值 | 含义 |
|----|------|
| 正整数 | 控制该佣兵随从的玩家 ID |
| 0 / 未设置 | 非佣兵实体或未分配控制方 |

dbf 无记录——推测为对局中服务端动态设置。
