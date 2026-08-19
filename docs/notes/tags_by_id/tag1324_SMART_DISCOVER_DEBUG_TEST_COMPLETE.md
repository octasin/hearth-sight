# SMART_DISCOVER_DEBUG_TEST_COMPLETE (1324)

## 机制

这是一个 Smart Discover 系统 debug 测试的状态标志 tag。用于标记 Smart Discover 测试是否已完成。

在 `SmartDiscoverDebugManager.ParseCheatCommand()` 的 "begin" 分支中，系统通过两种方式重置此 tag：
1. 客户端直接设置：`GameState.Get().GetGameEntity().SetTag(GAME_TAG.SMART_DISCOVER_DEBUG_TEST_COMPLETE, 0)`
2. 向服务端发送 debug 命令：`Network.Get().SendDebugConsoleCommand("settag 1324 1 0")`（将玩家 1 上的 tag 1324 设为 0）

tag 设置在 `GameEntity` 上（而非 Player），表明这是全局测试状态而非某个玩家专有。

**值的来源**：客户端在测试开始时重置为 0。后续可能由服务端在测试完成时设置为非零值（客户端代码中未找到设为非零的代码）。

**类型**：布尔（0 = 未完成，非零 = 完成）

**生命周期**：测试开始时重置为 0，测试过程中可能被服务端更新。仅在非 public 构建中生效。

## 代码引用

### SmartDiscoverDebugManager.cs — `ParseCheatCommand()` begin 分支（行：49-59）

```csharp
match = this.m_beginRegex.Match(line);
if (match.Success)
{
    Network.Get().SendDebugConsoleCommand("settag 1324 1 0");
    GameState.Get().GetGameEntity().SetTag(GAME_TAG.SMART_DISCOVER_DEBUG_TEST_COMPLETE, 0);
    string message = string.Format("Begin Smart Discover Test: {0}", match.Groups[1].Value);
    Log.SmartDiscover.ForceFilePrint(LogLevel.Info, message);
    this.m_currentTestName = match.Groups[1].Value;
    this.m_expectedResults.Clear();
    return true;
}
```

测试开始时，同时向服务端（`SendDebugConsoleCommand`）和客户端（`SetTag`）重置此 tag。注意两个重置调用：前者通过网络发送到服务端，后者直接修改客户端 GameEntity。这表明 tag 值可能需要客户端和服务端同步一致。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SMART_DISCOVER_DEBUG_ENTITY_1 | 1318 | 同一测试流程中使用的 entity 结果 tag |
| SMART_DISCOVER_DEBUG_ENTITY_2 | 1319 | 同一测试流程中使用的 entity 结果 tag |
| SMART_DISCOVER_DEBUG_ENTITY_3 | 1320 | 同一测试流程中使用的 entity 结果 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 测试未完成（或刚被重置） |
| 非零 | 测试已完成 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 值由谁在测试完成时设为非零 | 客户端代码仅展示了重置为 0 的逻辑，未找到设为非零的代码 | 可能由服务端设置 |
| 2 | 是否有消费端读取此 tag 的值 | 客户端代码中仅找到 SetTag，未找到对应的 GetTag | 可能由服务端或其他系统读取 |
| 3 | 是否有卡牌携带此 tag | CARD_TAG.json 中 0 条记录 | 无 |
