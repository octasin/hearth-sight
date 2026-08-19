> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

# DISABLE_TURN_INDICATORS (1448)

## 机制

这是一个运行时 tag，设置在 GameEntity 上，用于禁用回合指示器（Turn Start Indicator）的显示。回合指示器是每回合开始时在屏幕上显示的提示（如"你的回合"、"对手的回合"）。

客户端代码中，`TurnStartManager.IsTurnStartIndicatorDisabled()` 方法读取 GameEntity 的此 tag 值：当值大于 0 时，回合指示器被禁用，不显示回合开始提示。

从名称和代码逻辑推断，此 tag 用于某些特殊游戏模式或场景中，需要隐藏标准回合提示——例如教程关、冒险模式 BOSS 战、或剧情模式中不希望打断沉浸感的场景。

### 值的来源

值的来源和写入方未在客户端代码中——客户端仅读取（GetTag）。推测由服务端根据对局模式或场景设置到 GameEntity 上。dbf 中无此 tag 的记录（纯运行时 tag）。

### 生命周期

推测在对局初始化时由服务端设置，对局期间不变。客户端未发现 SetTag 写入调用，写入方由服务端控制。

## 代码引用

### TurnStartManager.cs — `IsTurnStartIndicatorDisabled()`（行：120）
```csharp
private bool IsTurnStartIndicatorDisabled()
{
    GameState gameState = GameState.Get();
    if (gameState == null)
    {
        return false;
    }
    GameEntity gameEntity = gameState.GetGameEntity();
    return gameEntity != null && gameEntity.GetTag(GAME_TAG.DISABLE_TURN_INDICATORS) > 0;
}
```
TurnStartManager 在判断是否显示回合指示器时，读取 GameEntity 的 DISABLE_TURN_INDICATORS tag。值大于 0 时禁用回合指示器。如果 GameState 或 GameEntity 为空（异常情况），默认返回 false（不禁止）。

## 关联 tag

无明确关联 tag。此 tag 在客户端代码中独立使用。

## 值语义

**类型**：数值（布尔语义）

| 值 | 含义 |
|----|------|
| 0 | 正常显示回合指示器 |
| >0 | 禁用回合指示器 |

值语义基于代码行为推断——代码使用 `> 0` 判断，因此任何正值都禁用指示器。
