# PUZZLE_PROGRESS_TOTAL (981)

## 机制

谜题（Puzzle）任务的总步数。与 `PUZZLE_PROGRESS` (980) 一起在谜题 UI 中显示进度（格式：`X / Y`，Y 即为此 tag 的值）。

CARD_TAG 中 0 条记录 —— 由关卡/Mission 配置在谜题初始化时设置，不在 dbf 中。

### 值的来源

关卡配置或 MissionEntity 在谜题开始时设置（表示谜题共有多少步）。

### 生命周期

- **写入**：谜题开始时设置
- **读取**：PuzzleController / PuzzleProgressUI 在 UI 刷新时读取
- **变化**：整个谜题对局期间不变（总步数固定）

## 代码引用

### PuzzleController.cs — `UpdateProgressText()`（行：115-122）& PuzzleProgressUI.cs — `UpdateText()`（行：39-50）

参见 `tag980_PUZZLE_PROGRESS.md` 中的完整代码引用。两个 tag 始终在同一 `GameStrings.Format("GAMEPLAY_PROGRESS_X_OF_Y")` 中联合使用——PUZZLE_PROGRESS 为分子，PUZZLE_PROGRESS_TOTAL 为分母。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PUZZLE_PROGRESS | 980 | 共同组成谜题进度——current/total 格式 |
| PUZZLE | 979 | 谜题类型标记 |

## 值语义

**类型**：数值（总步数）

| 值 | 含义 |
|----|------|
| 0 | 无谜题或未设置 |
| N (> 0) | 谜题共有 N 步需要完成 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 总步数由谁设置——关卡 JSON 配置、MissionEntity 子类还是服务端 | 设置路径不在本次搜索范围内 | 推测在 BOTA_MissionEntity 或其子类中硬编码或从关卡配置读取 |
