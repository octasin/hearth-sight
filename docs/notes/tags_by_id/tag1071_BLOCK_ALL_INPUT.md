# BLOCK_ALL_INPUT (1071)

## 机制

阻止所有玩家输入。挂载在 GameEntity 上，布尔型 tag。

GameState.IsTagBlockingInput() 方法检查此 tag：如果 GameEntity 拥有此 tag，返回 true，表示当前应屏蔽所有玩家操作。这个方法被其他系统（如输入管理器）调用来决定是否响应玩家点击/拖拽等操作。

与之前的"抑制语音"类 tag（1050、1055）不同，此 tag 影响范围更广——不是针对特定提示，而是全局封锁交互。tag ID 1071 与一系列 puzzle/special-mode tag 相邻（PUZZLE_MODE=1073 等，基于枚举 ID 相邻推断，代码中未找到直接逻辑关联）。

### 值的来源

服务端设置。客户端代码中未找到 SetTag 调用。

### 生命周期

对局中由服务端按需设置和清除。通常在过场动画、剧情事件、服务器处理延迟等需要临时阻止玩家操作的场景中短暂激活。

## 代码引用

### GameState.cs — `IsTagBlockingInput()`（行：576-579）
```csharp
public bool IsTagBlockingInput()
{
    return this.m_gameEntity != null && this.m_gameEntity.HasTag(GAME_TAG.BLOCK_ALL_INPUT);
}
```
GameEntity 存在且有此 tag 时返回 true。m_gameEntity 为 null 时安全返回 false（不阻塞）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PUZZLE_MODE | 1073 | tag ID 相邻：puzzle 模式下通常需要 BlockInput 配合使用 |
| SUPPRESS_JOBS_DONE_VO | 1055 | 同组：特殊模式的 UI/输入控制 tag |
| HIDE_OUT_OF_CARDS_WARNING | 1050 | 同组：特殊模式的 UI 抑制 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常输入——玩家可以操作 |
| 1 | 封锁所有输入——游戏不响应任何玩家操作 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | IsTagBlockingInput 被哪些输入系统调用——有多少个调用点，具体封锁了哪些操作（点击？拖拽？快捷键？） | 搜索按 tag 名在 Assembly-CSharp 中进行，未搜索 IsTagBlockingInput 方法的调用点。搜索范围：Assembly-CSharp 的 4093 个 .cs 文件中按 tag 名称搜索 | GameState.cs 中的简单方法公开给全项目调用，调用者可能分布在 InputManager、TouchScreenKeyboard 等多个 UI/输入系统中 |
| 2 | 服务端在哪些具体场景下设置/清除此 tag | 无服务端代码 | 相邻 tag 群（PUZZLE_MODE、SUPPRESS_JOBS_DONE_VO 等）暗示 puzzle/冒险模式；过场动画也可能使用 |
