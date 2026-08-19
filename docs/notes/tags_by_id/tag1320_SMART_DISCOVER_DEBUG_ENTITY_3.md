# SMART_DISCOVER_DEBUG_ENTITY_3 (1320)

## 机制

这是一个 Smart Discover 系统的 debug tag，用于存储和显示智能发现结果中的第三个实体 card database ID。与 `SMART_DISCOVER_DEBUG_ENTITY_1` (1318) 和 `ENTITY_2` (1319) 组成三元组，共同表示 Smart Discover 返回的三选一结果。

在 `SmartDiscoverDebugManager` 中有两处消费代码：

1. **`Update()` 方法（每帧）**：从友好方 Player entity 读取 `SMART_DISCOVER_DEBUG_ENTITY_3` 的值，若 ENTITY_1 非零，则三个 ENTITY tag 一起通过 `DefLoader` 解析为实体名称，显示为 "Results:\n1. {名1}\n2. {名2}\n3. {名3}"。

2. **`ParseEndCommand()` 方法**：当 debug 测试命令结束时，读取友好方 Player 上三个 ENTITY tag 的值，与预期结果列表比对，判断测试通过或失败。

**值的来源**：未确认——客户端代码中未找到 `SetTag` 调用。值很可能由服务端在执行 Smart Discover 逻辑后设置到 Player entity 上。

**类型**：数值（database ID 引用）

**生命周期**：运行时由服务端在 Smart Discover 执行后设置，客户端在 `Update()` 中每帧读取显示。仅在非 public 构建中生效。

## 代码引用

### SmartDiscoverDebugManager.cs — `Update()`（行：161-203）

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
    // ... (passive eval results follow)
}
```

三个 ENTITY tag 的显示由 ENTITY_1 非零触发。ENTITY_3 对应 "Results:" 的第三个条目。

### SmartDiscoverDebugManager.cs — `ParseEndCommand()`（行：118-158）

```csharp
// ...
EntityDef entityDef = DefLoader.Get().GetEntityDef(friendlySidePlayer.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_ENTITY_3), false);
if (entityDef != null)
{
    arg3 = entityDef.GetName();
}
// ... 与预期结果比对，判断 passed/FAILED
```

测试验证阶段读取三个 ENTITY tag，与 `m_expectedResults` 列表比对。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SMART_DISCOVER_DEBUG_ENTITY_1 | 1318 | 同一方法中读取，存储第一个结果实体的 card DBID |
| SMART_DISCOVER_DEBUG_ENTITY_2 | 1319 | 同一方法中读取，存储第二个结果实体的 card DBID |
| SMART_DISCOVER_DEBUG_TEST_COMPLETE | 1324 | test begin 时重置 |

## 值语义

**类型**：数值（database ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无 Smart Discover 结果，或 ENTITY_1 为 0 时此值未被读取显示 |
| >0 | 智能发现的第三个结果卡牌的 database ID |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 值由谁设置（服务端逻辑） | 客户端代码中未找到 SetTag 调用 | 服务端 Smart Discover 逻辑 |
| 2 | 是否有卡牌携带此 tag | CARD_TAG.json 中 0 条记录；仅在运行时设置在 Player entity 上 | 无 |
