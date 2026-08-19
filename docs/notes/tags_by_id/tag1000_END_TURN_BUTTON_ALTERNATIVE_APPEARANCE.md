# END_TURN_BUTTON_ALTERNATIVE_APPEARANCE (1000)

## 机制

控制"结束回合"按钮的视觉外观。挂载在 GameEntity 上，值为整数索引。

消费逻辑：服务端设置此 tag 后，GameEntity.OnTagChanged 检测到变化，调用 EndTurnButton.ApplyAlternativeAppearance()。该方法读取 tag 值，仅当值为 1 时执行材质替换——从 m_AlternativeMaterials[0] 取材质应用到按钮 Renderer，然后调用 UpdateButtonText()。值为 0 或其他值时直接 return，按钮保持当前外观不做任何更改。

与 TURN_INDICATOR_ALTERNATIVE_APPEARANCE (1027) 同属 GameEntity.OnTagChanged 中的 UI 外观 tag 组。两者设计存在不对称：本 tag 仅处理值=1 的情况（其他值一律跳过），而 1027 将任意非零值解释为替代 prefab 索引。

### 值的来源

服务端设置。客户端代码中未找到 SetTag 调用。

### 生命周期

在 OnTagChanged 中响应式读取——tag 值变化时立即更新按钮外观。tag 值在游戏进程中可能被服务端多次更改。

## 代码引用

### EndTurnButton.cs — `GetCurrentAlternativeAppearanceIndex()`（行：377-390）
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
    return gameEntity.GetTag(GAME_TAG.END_TURN_BUTTON_ALTERNATIVE_APPEARANCE);
}
```
从 GameEntity 读取 tag 值作为外观索引。gameState 或 gameEntity 为 null 时安全回退为 0。

### EndTurnButton.cs — `ApplyAlternativeAppearance()`（行：393-412）
```csharp
public void ApplyAlternativeAppearance()
{
    int currentAlternativeAppearanceIndex = this.GetCurrentAlternativeAppearanceIndex();
    if (currentAlternativeAppearanceIndex != 1)
    {
        return;
    }
    if (this.m_AlternativeMaterials.Count >= currentAlternativeAppearanceIndex
        && this.m_AlternativeMaterials[currentAlternativeAppearanceIndex - 1] != null)
    {
        this.m_EndTurnButtonMesh.GetComponent<Renderer>()
            .SetMaterial(this.m_AlternativeMaterials[currentAlternativeAppearanceIndex - 1]);
    }
    else
    {
        Log.Gameplay.PrintError(
            "EndTurnButton.ApplyAlternativeAppearance(): No material exists for appearance {0}.",
            new object[] { currentAlternativeAppearanceIndex });
    }
    this.UpdateButtonText();
}
```
仅当外观索引为 1 时执行材质替换。材质列表索引越界或为空时记录错误并跳过，按钮保持当前外观（不执行 SetMaterial）。切换后总是调用 UpdateButtonText()。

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
            if (tag != GAME_TAG.TURN)
            {
                if (tag != GAME_TAG.END_TURN_BUTTON_ALTERNATIVE_APPEARANCE)
                {
                    return;
                }
                EndTurnButton.Get().ApplyAlternativeAppearance();
                return;
            }
            // ... TURN handling ...
        }
        else
        {
            if (tag == GAME_TAG.TURN_INDICATOR_ALTERNATIVE_APPEARANCE)
            {
                TurnStartManager.Get().ApplyAlternativeAppearance();
                return;
            }
            // ... COIN_MANA_GEM handling ...
        }
    }
    // ... higher tag handling ...
}
```
GameEntity 的 tag 变化中枢——END_TURN_BUTTON_ALTERNATIVE_APPEARANCE 的消费入口。tag 变化时立即触发 ApplyAlternativeAppearance()。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TURN_INDICATOR_ALTERNATIVE_APPEARANCE | 1027 | 同模式：GameEntity 上的外观索引，OnTagChanged 中对称处理 |
| TURN | 1 | 同一级联判断分支中的相邻处理逻辑 |
| COIN_MANA_GEM | 478 | 同一级联判断分支中的相邻处理逻辑 |

## 值语义

**类型**：整数（外观索引）

| 值 | 含义 |
|----|------|
| 0 | 默认外观——保持 EndTurnButton 原本材质和文字 |
| 1 | 替代外观——应用 m_AlternativeMaterials[0] 的材质，同时更新按钮文字 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 外观索引 >1 的用途 | 客户端代码仅处理值 1，值 0 被跳过（等于默认）。但 tag 是整数类型，理论上服务端可设置更大值 | ApplyAlternativeAppearance() 中索引 2+ 时 `currentAlternativeAppearanceIndex != 1` 直接 return，不应用任何材质 |
| 2 | 服务端何种游戏模式/条件设置此 tag | 无服务端代码 | 关联 tag 中有 PUZZLE_COMPLETED(984)、PUZZLE_NAME(1026) 等谜题相关 tag，暗示与特殊游戏模式有关 |
| 3 | m_AlternativeMaterials 列表由谁填充、何时初始化 | 客户端代码不可得（Unity prefab 配置） | EndTurnButton 是一个 MonoBehaviour，材质列表通常由 Unity inspector 或 prefab 在初始化时填充 |
