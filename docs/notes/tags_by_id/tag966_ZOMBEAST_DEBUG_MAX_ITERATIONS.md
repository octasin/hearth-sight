# ZOMBEAST_DEBUG_MAX_ITERATIONS (966)

## 机制

开发调试卷标——Zombeast 生成所需的总迭代次数上限。仅在非公开版本中使用。

与 `ZOMBEAST_DEBUG_CURRENT_BEAST_DATABASE_ID` (964) 和 `ZOMBEAST_DEBUG_CURRENT_ITERATION` (965) 共同在 `ZombeastDebugManager.Update()` 中显示 debug 文本。全部从 `friendlySidePlayer` 读取，全部为 0 时不显示。

CARD_TAG 中 0 条记录 —— 调试 tag，仅开发环境。

### 值的来源

服务端在 Zombeast 生成过程开始时设置——表示总共需要多少次迭代来构建最终 Zombeast。

### 生命周期

Zombeast 生成过程开始时设置，期间不变。仅非公开版本读取。

## 代码引用

### ZombeastDebugManager.cs — `Update()`（行：48）

```csharp
friendlySidePlayer.GetTag(GAME_TAG.ZOMBEAST_DEBUG_MAX_ITERATIONS)
```

参见 `tag964_ZOMBEAST_DEBUG_CURRENT_BEAST_DATABASE_ID.md` 中的完整代码引用。三个 tag 在同一 `string.Format` 中联合显示为 `{current}/{max}` 格式。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZOMBEAST_DEBUG_CURRENT_BEAST_DATABASE_ID | 964 | 同一 debug 显示中的野兽 card ID |
| ZOMBEAST_DEBUG_CURRENT_ITERATION | 965 | 同一 debug 显示中的当前迭代次数 |

## 值语义

**类型**：数值（迭代总数）

| 值 | 含义 |
|----|------|
| 0 | 无 Zombeast 正在生成 |
| N (> 0) | Zombeast 生成需要 N 次迭代 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | tag 值的设置逻辑——服务端如何确定迭代总数 | 服务端逻辑，调试 tag | 仅在开发构建中可见 |
