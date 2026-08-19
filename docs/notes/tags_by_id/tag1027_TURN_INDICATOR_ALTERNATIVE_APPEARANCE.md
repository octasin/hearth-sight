# TURN_INDICATOR_ALTERNATIVE_APPEARANCE (1027)

## 机制

控制"回合开始提示"（Turn Start Indicator）的视觉外观。挂载在 GameEntity 上，值为整数索引：0 表示使用默认的回合开始提示 prefab，非零值选择替代 prefab。

流程分两步：
1. **触发**：GameEntity.OnTagChanged 检测到此 tag 变化 → 调用 TurnStartManager.ApplyAlternativeAppearance()
2. **实例化**：TurnStartManager 启动协程 InstantiateTurnStartIndicator()——先销毁旧的提示实例（等待其 Show 动画完成），然后读取 tag 值选择要实例化的 prefab

如果 DISABLE_TURN_INDICATORS (1448) 为真（>0），即使此 tag 有值也不会生成任何回合提示。

此 tag 与 END_TURN_BUTTON_ALTERNATIVE_APPEARANCE (1000) 同属 GameEntity.OnTagChanged 中的 UI 外观 tag 组。两者存在设计不对称：本 tag 将任意非零值解释为替代 prefab 索引（只要列表足够长），而 1000 仅处理值=1 的情况（其他值一律跳过不做任何操作）。

### 值的来源

服务端设置。客户端代码中未找到 SetTag 调用。

### 生命周期

每次 tag 值变化时触发外观更新。旧的回合提示实例会被销毁后重新生成。

## 代码引用

### TurnStartManager.cs — `GetCurrentAlternativeAppearanceIndex()`（行：96-109）
```csharp
private int GetCurrentAlternativeAppearanceIndex()
{
    GameState gameState = GameState.Get();
    if (gameState == null)
    {
        return 0;
    }
    GameEntity gameEntity = gameState.GetGameEntity();
    if (gameEntity == null)
    {
        return 0;
    }
    return gameEntity.GetTag(GAME_TAG.TURN_INDICATOR_ALTERNATIVE_APPEARANCE);
}
```
从 GameEntity 读取 tag 值作为外观索引。

### TurnStartManager.cs — `InstantiateTurnStartIndicator()`（行：130-162）
```csharp
private IEnumerator InstantiateTurnStartIndicator()
{
    if (this.m_turnStartInstance != null)
    {
        while (this.m_turnStartInstance.IsShown())
        {
            yield return null;
        }
        UnityEngine.Object.Destroy(this.m_turnStartInstance);
    }
    if (this.IsTurnStartIndicatorDisabled())
    {
        yield break;
    }
    int currentAlternativeAppearanceIndex = this.GetCurrentAlternativeAppearanceIndex();
    if (currentAlternativeAppearanceIndex == 0)
    {
        this.m_turnStartInstance = UnityEngine.Object.Instantiate<TurnStartIndicator>(
            this.m_turnStartPrefab);
    }
    else if (this.m_alternativeTurnStartPrefab.Count >= currentAlternativeAppearanceIndex)
    {
        this.m_turnStartInstance = UnityEngine.Object.Instantiate<TurnStartIndicator>(
            this.m_alternativeTurnStartPrefab[currentAlternativeAppearanceIndex - 1]);
    }
    if (this.m_turnStartInstance != null)
    {
        this.m_turnStartInstance.transform.parent = base.transform;
    }
    else
    {
        Debug.LogError(string.Format(
            "TurnStartManager.InstantiateTurnStartIndicator() - FAILED to instantiate " +
            "turn start prefab for appearance {0}", currentAlternativeAppearanceIndex));
    }
    yield break;
}
```
外观索引为 0 时使用默认 prefab（m_turnStartPrefab）。非零时从替代 prefab 列表（m_alternativeTurnStartPrefab）中取 `index-1` 位置的 prefab 实例化。列表不足时产生错误日志且 m_turnStartInstance 为 null。

### TurnStartManager.cs — `IsTurnStartIndicatorDisabled()`（行：112-121）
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
DISABLE_TURN_INDICATORS 为真时，不生成任何回合提示，包括替代外观版本。

### GameEntity.cs — `OnTagChanged()`（行：678-714）
```csharp
public override void OnTagChanged(TagDelta change)
{
    base.OnTagChanged(change);
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.COIN_MANA_GEM)
    {
        if (tag <= GAME_TAG.END_TURN_BUTTON_ALTERNATIVE_APPEARANCE)
        {
            // ... END_TURN_BUTTON_ALTERNATIVE_APPEARANCE, TURN ...
        }
        else
        {
            if (tag == GAME_TAG.TURN_INDICATOR_ALTERNATIVE_APPEARANCE)
            {
                TurnStartManager.Get().ApplyAlternativeAppearance();
                return;
            }
            // ... COIN_MANA_GEM ...
        }
    }
    // ...
}
```
GameEntity 的 tag 变化中枢——TURN_INDICATOR_ALTERNATIVE_APPEARANCE 的消费入口。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| END_TURN_BUTTON_ALTERNATIVE_APPEARANCE | 1000 | 不对称设计：同一分支相邻处理，但本 tag 处理任意非零值（索引映射），1000 仅处理值=1 |
| DISABLE_TURN_INDICATORS | 1448 | 覆盖关系：此 tag >0 时跳过所有回合提示生成，包括替代外观 |
| TURN | 1 | 同一级联判断分支内 |

## 值语义

**类型**：整数（外观索引）

| 值 | 含义 |
|----|------|
| 0 | 默认外观——使用 m_turnStartPrefab 实例化 |
| N (N>0) | 替代外观——使用 m_alternativeTurnStartPrefab[N-1] 实例化 |
| N (索引越界) | 实例化失败，记录错误日志，无回合提示显示 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 有多少种替代 prefab、各对应什么视觉主题 | m_alternativeTurnStartPrefab 是 Unity prefab 列表，反编译无法确定其内容和数量 | 索引访问模式 `[currentAlternativeAppearanceIndex - 1]` 表明至少 1 个 |
| 2 | 服务端在何种游戏模式/条件下设置此 tag | 无服务端代码 | 与 END_TURN_BUTTON_ALTERNATIVE_APPEARANCE(1000) 对称，两者可能在同一类游戏模式中搭配使用 |
| 3 | 旧的回合提示实例被销毁后是否影响动画过渡 | 客户端表现逻辑 | 协程等待 IsShown() 返回 false 后才销毁，说明设计上考虑了动画完成 |
