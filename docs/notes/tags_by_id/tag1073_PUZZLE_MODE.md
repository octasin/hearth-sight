# PUZZLE_MODE (1073)

## 机制

标记当前对局处于谜题模式。挂载在 GameEntity 上，布尔型 tag。

已知客户端消费场景：MulliganManager 在判断是否跳过起手换牌时检查此 tag。当 GameEntity 拥有 PUZZLE_MODE 且当前为观战者时（`IsSpectator() && HasTag(PUZZLE_MODE)`），会触发跳过换牌阶段的逻辑。

此 tag 与一系列谜题相关 tag 相邻：PUZZLE_COMPLETED(984)、PREVIOUS_PUZZLE_COMPLETED(1042)、PUZZLE_NAME(1026) 以及更早的 PUZZLE_TYPE 等。PUZZLE_MODE 标记了整局游戏的模式类型——其他 puzzle 组件（如 PuzzleTurnStartIndicator）不直接读取 PUZZLE_MODE，而是读取具体的子 tag（如 PUZZLE_NAME），这些子 tag 的语义本身已隐含谜题模式的上下文。

### 值的来源

服务端设置。客户端代码中未找到 SetTag 调用。

### 生命周期

对局初始化时服务端设置，整局有效，对局中不变。

## 代码引用

### MulliganManager.cs — 谜题模式跳过换牌（行：880-881）
```csharp
bool flag = GameMgr.Get().IsSpectator()
    && GameState.Get().GetGameEntity().HasTag(GAME_TAG.PUZZLE_MODE);
if (GameState.Get().IsPastBeginPhase() || flag)
{
    this.m_SkipMulliganForResume = this.SkipMulliganForResume();
    // ...
}
```
观战者在谜题模式对局中自动跳过换牌阶段。`IsPastBeginPhase()` 或 PUZZLE_MODE 为真的观战者都触发跳过逻辑。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PUZZLE_COMPLETED | 984 | 同体系：谜题完成状态 |
| PREVIOUS_PUZZLE_COMPLETED | 1042 | 同体系：前一关谜题的完成状态 |
| PUZZLE_NAME | 1026 | 同体系：谜题的 card ID |
| BLOCK_ALL_INPUT | 1071 | tag ID 相邻（基于枚举位置推断，代码中未找到直接逻辑关联） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非谜题模式——正常对局 |
| 1 | 谜题模式——对局为谜题/实验室关卡 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 客户端中 PUZZLE_MODE 的完整消费点列表——是否还有其他系统读取此 tag | 索引显示 MulliganManager.cs 中有一处 HasTag。搜索按 tag 名进行，可能遗漏间接引用 | 谜题 UI 组件（PuzzleTurnStartIndicator）不直接检查 PUZZLE_MODE，可能通过 PUZZLE_NAME 等 tag 间接依赖 |
| 2 | 对非观战者玩家跳过换牌是否是 PUZZLE_MODE 的设计意图，还是仅观战者有此行为 | MulliganManager 代码中 `IsSpectator() && HasTag(PUZZLE_MODE)` 将条件限制为观战者 | 非观战者的谜题对局可能仍正常走换牌流程 |
