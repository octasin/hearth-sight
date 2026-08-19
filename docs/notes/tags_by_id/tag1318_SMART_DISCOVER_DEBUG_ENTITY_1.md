# SMART_DISCOVER_DEBUG_ENTITY_1 (1318)

## 机制

这是一个 Smart Discover 系统的 debug tag，用于存储和显示智能发现结果中的第一个实体 card database ID。

在 `SmartDiscoverDebugManager` 中有两处消费代码：

1. **`Update()` 方法（每帧）**：从友好方 Player entity 读取 `SMART_DISCOVER_DEBUG_ENTITY_1` 的值，若值非零则通过 `DefLoader` 查找对应 `EntityDef` 获取名称，与 ENTITY_2、ENTITY_3 的结果一起显示在屏幕调试文字中（"Results:\n1. {名}\n2. {名}\n3. {名}"）。

2. **`ParseEndCommand()` 方法**：当 debug 测试命令结束时，读取友好方 Player 上三个 ENTITY tag 的值，与预期结果列表对比，判断测试是否通过。还会同时显示 "Received results" 日志。

若同时存在被动评估结果（`SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_*` tag），则在屏幕下方显示这些被动结果。

**值的来源**：未确认——客户端代码中未找到 `SetTag` 调用。值很可能由服务端在执行 Smart Discover 逻辑后设置到 Player entity 上。debug 测试开始时（`ParseCheatCommand` 的 "begin" 分支）会通过 `SetTag` 重置 `SMART_DISCOVER_DEBUG_TEST_COMPLETE` tag。

**类型**：数值（database ID 引用）

**生命周期**：运行时由服务端在 Smart Discover 执行后设置，客户端在 `Update()` 中每帧读取显示。仅在非 public 构建中生效。

## 代码引用

### SmartDiscoverDebugManager.cs — `Update()`（行：161-222）

```csharp
private void Update()
{
    if (HearthstoneApplication.IsPublic())
    {
        return;
    }
    GameState gameState = GameState.Get();
    if (gameState == null)
    {
        return;
    }
    Player friendlySidePlayer = gameState.GetFriendlySidePlayer();
    if (friendlySidePlayer == null)
    {
        return;
    }
    int tag = friendlySidePlayer.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_ENTITY_1);
    if (tag != 0)
    {
        EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
        string arg = "Unknown";
        if (entityDef != null)
        {
            arg = entityDef.GetName();
        }
        tag = friendlySidePlayer.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_ENTITY_2);
        entityDef = DefLoader.Get().GetEntityDef(tag, true);
        string arg2 = "Unknown";
        if (entityDef != null)
        {
            arg2 = entityDef.GetName();
        }
        tag = friendlySidePlayer.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_ENTITY_3);
        entityDef = DefLoader.Get().GetEntityDef(tag, true);
        string arg3 = "Unknown";
        if (entityDef != null)
        {
            arg3 = entityDef.GetName();
        }
        string text = string.Format("Results:\n1. {0}\n2. {1}\n3. {2}", arg, arg2, arg3);
        Vector3 position = new Vector3((float)Screen.width, (float)Screen.height, 0f);
        DebugTextManager.Get().DrawDebugText(text, position, 0f, true, "", null);
    }
    // ... (passive eval results display follows)
}
```

每帧从友好方 Player 读取三个 debug entity tag，通过 `DefLoader` 解析名称后显示在屏幕右上角。SMART_DISCOVER_DEBUG_ENTITY_1 仅在值非零时才显示（此时其他两个 tag 也应有值）。

### SmartDiscoverDebugManager.cs — `ParseEndCommand()`（行：118-158）

```csharp
private void ParseEndCommand(Match match)
{
    bool flag = true;
    Player friendlySidePlayer = GameState.Get().GetFriendlySidePlayer();
    string arg = "CHOICE_1_INVALID";
    string arg2 = "CHOICE_2_INVALID";
    string arg3 = "CHOICE_3_INVALID";
    EntityDef entityDef = DefLoader.Get().GetEntityDef(friendlySidePlayer.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_ENTITY_1), false);
    if (entityDef != null)
    {
        arg = entityDef.GetName();
    }
    entityDef = DefLoader.Get().GetEntityDef(friendlySidePlayer.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_ENTITY_2), false);
    if (entityDef != null)
    {
        arg2 = entityDef.GetName();
    }
    entityDef = DefLoader.Get().GetEntityDef(friendlySidePlayer.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_ENTITY_3), false);
    if (entityDef != null)
    {
        arg3 = entityDef.GetName();
    }
    string message = string.Format("Received results: {0}, {1}, {2}", arg, arg2, arg3);
    Log.SmartDiscover.ForceFilePrint(LogLevel.Info, message);
    foreach (string cardId in this.m_expectedResults)
    {
        int num = GameUtils.TranslateCardIdToDbId(cardId, false);
        if (num == 0)
        {
            flag = false;
            break;
        }
        if (num != friendlySidePlayer.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_ENTITY_1) && 
            num != friendlySidePlayer.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_ENTITY_2) && 
            num != friendlySidePlayer.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_ENTITY_3))
        {
            flag = false;
            break;
        }
    }
    string message2 = string.Format("Test {0} {1}\n", this.m_currentTestName, flag ? "passed" : "FAILED");
    Log.SmartDiscover.ForceFilePrint(LogLevel.Info, message2);
}
```

在 debug 测试的 "end" 阶段，将三个 debug entity tag 的实际值与预期结果列表比对，判断测试是否通过（passed / FAILED），并写入日志。

注：`ParseCheatCommand` 的 "begin" 分支中还有 `Network.Get().SendDebugConsoleCommand("settag 1324 1 0")`——通过网络向服务端发送命令将 `SMART_DISCOVER_DEBUG_TEST_COMPLETE` (1324) 在玩家 1 上重置为 0。这确认了部分 SMART_DISCOVER_DEBUG tag 值由服务端维护。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SMART_DISCOVER_DEBUG_ENTITY_2 | 1319 | 同一方法中读取，存储第二个结果实体的 card DBID |
| SMART_DISCOVER_DEBUG_ENTITY_3 | 1320 | 同一方法中读取，存储第三个结果实体的 card DBID |
| SMART_DISCOVER_DEBUG_TEST_COMPLETE | 1324 | test begin 时重置为 0 |
| SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_1 | 1328 | 同一 Update 方法中处理被动评估结果 |

## 值语义

**类型**：数值（database ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无 Smart Discover 结果，调试 UI 不显示 |
| >0 | 智能发现的第一个结果卡牌的 database ID |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 值由谁设置（服务端逻辑） | 客户端代码中未找到 SetTag 调用 | 服务端 Smart Discover 逻辑 |
| 2 | Smart Discover 的具体算法和规则 | 客户端 C# 中无对应 gameplay 逻辑 | 服务端逻辑 |
| 3 | 是否有卡牌携带此 tag | CARD_TAG.json 中 0 条记录；仅在运行时设置在 Player entity 上 | 无 |
