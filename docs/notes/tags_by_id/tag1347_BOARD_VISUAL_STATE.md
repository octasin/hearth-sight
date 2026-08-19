# BOARD_VISUAL_STATE (1347)

## 机制

此 tag 控制游戏棋盘的视觉状态。设置在 GameEntity（对局实体）上，通过枚举值 `TAG_BOARD_VISUAL_STATE` 切换棋盘的视觉表现。

GameEntity 在两个时机处理此 tag：
1. **对局初始化时**（`InitRealTimeValues`）：遍历服务端下发的初始 tag 列表，若此 tag 值 > 0 则立即切换棋盘视觉状态。
2. **tag 变更时**（`OnTagChanged`）：当服务端推送此 tag 的变化通知时，调用 `Board.Get().ChangeBoardVisualState()` 切换。

枚举值定义了五种棋盘状态：NONE（默认）、SHOP（推测为战棋酒馆/商店界面）、COMBAT（推测为战棋战斗阶段）、STW 和 ORG。枚举值命名强烈暗示战棋模式用途（招募阶段 SHOP 与战斗阶段 COMBAT 的切换），但代码位于通用 GameEntity 中，不排除其他模式使用。

### 值的来源

CARD_TAG 中无记录（0 条）。值由服务端在对局初始化或运行时通过 tag 变更推送，客户端仅消费不产生。

### 生命周期

对局初始化时设置初始值，对局中服务端可随时推送变更（如战棋的招募→战斗→招募循环）。客户端收到变更后即时响应切换棋盘视觉。

## 代码引用

### GameEntity.cs — `InitRealTimeValues()`（行：594-638）
```csharp
public override void InitRealTimeValues(List<Network.Entity.Tag> tags)
{
    base.InitRealTimeValues(tags);
    foreach (Network.Entity.Tag tag in tags)
    {
        GAME_TAG name = (GAME_TAG)tag.Name;
        // ... STEP, TURN, COIN_MANA_GEM ...
        if (name != GAME_TAG.BOARD_VISUAL_STATE)
        {
            // ... BACON_ALT_TAVERN_IN_PROGRESS ...
            continue;
        }
        else
        {
            if (tag.Value > 0)
            {
                Board.Get().ChangeBoardVisualState((TAG_BOARD_VISUAL_STATE)tag.Value);
                continue;
            }
            continue;
        }
        // ...
    }
}
```
对局初始化时，遍历服务端下发的所有 tag，当遇到 BOARD_VISUAL_STATE 且值 > 0 时，调用 `ChangeBoardVisualState` 设置初始棋盘状态。

### GameEntity.cs — `OnTagChanged()`（行：678-727）
```csharp
public override void OnTagChanged(TagDelta change)
{
    base.OnTagChanged(change);
    GAME_TAG tag = (GAME_TAG)change.tag;
    // ... TURN, STEP, COIN_MANA_GEM ...
    if (tag == GAME_TAG.BOARD_VISUAL_STATE)
    {
        Board.Get().ChangeBoardVisualState((TAG_BOARD_VISUAL_STATE)change.newValue);
        return;
    }
    // ...
}
```
tag 变更时立即调用 `ChangeBoardVisualState`，将枚举值转换为对应视觉状态。

### TAG_BOARD_VISUAL_STATE.cs — 枚举定义（行：4-16）
```csharp
public enum TAG_BOARD_VISUAL_STATE
{
    NONE,
    SHOP,
    COMBAT,
    STW,
    ORG
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COIN_MANA_GEM | 1208 | 同一 tag 处理分支中相邻检查 |

## 值语义

**类型**：枚举（`TAG_BOARD_VISUAL_STATE`）

| 值 | 含义 |
|----|------|
| 0 (NONE) | 默认棋盘状态，不触发切换 |
| 1 (SHOP) | 战棋酒馆/商店界面 |
| 2 (COMBAT) | 战棋战斗阶段 |
| 3 (STW) | STW 模式棋盘 |
| 4 (ORG) | ORG 模式棋盘 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | STW 和 ORG 具体对应什么游戏模式 | 枚举定义无注释，客户端代码中无说明性文本 | 枚举名分别为 STW 和 ORG |
| 2 | 此 tag 是否仅在战棋模式使用 | 代码在通用 GameEntity 中处理，但值语义高度对应战棋 | SWITCH 和 COMBAT 是战棋典型状态 |
