# PUZZLE_PROGRESS (980)

## 机制

追踪谜题（Puzzle）任务中当前已完成的步数。与 `PUZZLE_PROGRESS_TOTAL` (981) 一起使用，在谜题 UI 中显示进度（格式：`X / Y`，通过 `GameStrings.Format("GAMEPLAY_PROGRESS_X_OF_Y")` 本地化）。

CARD_TAG 中 0 条记录 —— 运行时动态累计值，不在 dbf 中静态定义。

### 值的来源

谜题步骤完成时由 PuzzleController 递增（`PuzzleTurnStartIndicator.IncrementProgress` 等方法）。

### 生命周期

- **写入**：谜题步骤完成时递增
- **读取**：PuzzleController / PuzzleProgressUI 在刷新 UI 时读取
- **变化**：谜题对局期间递增；新谜题开始时重置

## 代码引用

### PuzzleController.cs — `UpdateProgressText()`（行：115-122）

```csharp
private void UpdateProgressText()
{
    this.m_ProgressText.Text = GameStrings.Format("GAMEPLAY_PROGRESS_X_OF_Y", new object[]
    {
        this.GetEntity().GetTag(GAME_TAG.PUZZLE_PROGRESS),
        this.GetEntity().GetTag(GAME_TAG.PUZZLE_PROGRESS_TOTAL)
    });
    this.m_puzzleProgressUI.UpdateText(this.GetEntity());
}
```

### PuzzleProgressUI.cs — `UpdateText()`（行：39-50）

```csharp
public void UpdateText(Entity puzzleEntity)
{
    this.m_currentPuzzleProgress = puzzleEntity.GetTag(GAME_TAG.PUZZLE_PROGRESS);
    this.m_totalPuzzleProgress = puzzleEntity.GetTag(GAME_TAG.PUZZLE_PROGRESS_TOTAL);
    this.m_ProgressText.Text = GameStrings.Format("GAMEPLAY_PROGRESS_X_OF_Y", ...);
    this.m_PuzzleNameText.Text = puzzleEntity.GetName();
    this.m_PuzzleDescriptionText.Text = puzzleEntity.GetCardTextInHand();
}
```

谜题描述面板更新——同时显示进度、谜题名称和描述文本。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PUZZLE_PROGRESS_TOTAL | 981 | 共同组成谜题进度——current/total 格式 |
| PUZZLE | 979 | 谜题类型标记 |

## 值语义

**类型**：数值（已完成步数）

| 值 | 含义 |
|----|------|
| 0 | 谜题尚未完成任何步骤 |
| N (> 0) | 已完成 N 步 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | `IncrementPuzzleProgress()` 的具体触发条件 | 相关逻辑在 BOTA_MissionEntity 和 PuzzleTurnStartIndicator 中，未详细展开 | 可能在对局开始/结束时自动递增 |
