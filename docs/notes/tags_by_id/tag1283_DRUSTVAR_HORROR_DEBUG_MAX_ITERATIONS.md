# DRUSTVAR_HORROR_DEBUG_MAX_ITERATIONS (1283)

## 机制

这是一个客户端调试 tag，用于 Drustvar Horror 游戏模式的开发调试。它记录 Horror 生物生成过程的最大迭代次数。

在 `DrustvarHorrorDebugManager.Update()` 中，游戏每帧从友好方 Player entity 读取此 tag，与 `DRUSTVAR_HORROR_DEBUG_CURRENT_ITERATION` (1281) 组合显示为 "Generated: 当前/最大" 格式的调试文字。

**值的来源**：未确认——客户端代码中未找到 `SetTag` 调用。值很可能由服务端在 Horror 生成过程开始时设置。

**类型**：数值

**生命周期**：客户端只读（`GetTag`），未确认设置方。推测由服务端在 Drustvar Horror 遭遇战中设置，对局结束后随 Player entity 一起销毁。详见「未确认汇总」#1。

## 代码引用

### DrustvarHorrorDebugManager.cs — `Update()`（行：21-51）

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
    int tag = friendlySidePlayer.GetTag(GAME_TAG.DRUSTVAR_HORROR_DEBUG_CURRENT_SPELL_DATABASE_ID);
    if (tag == 0)
    {
        return;
    }
    EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
    string arg = "Unknown";
    if (entityDef != null)
    {
        arg = entityDef.GetName();
    }
    string text = string.Format("Horror being generated: {0}\nGenerated: {1}/{2}", arg,
        friendlySidePlayer.GetTag(GAME_TAG.DRUSTVAR_HORROR_DEBUG_CURRENT_ITERATION),
        friendlySidePlayer.GetTag(GAME_TAG.DRUSTVAR_HORROR_DEBUG_MAX_ITERATIONS));
    Vector3 position = new Vector3((float)Screen.width, (float)Screen.height, 0f);
    DebugTextManager.Get().DrawDebugText(text, position, 0f, true, "", null);
}
```

`MAX_ITERATIONS` 作为格式化字符串的 `{2}` 占位符，显示在 "Generated: X/Y" 的 Y 位置。仅在生产构建的 public 版本之外运行。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DRUSTVAR_HORROR_DEBUG_CURRENT_SPELL_DATABASE_ID | 1280 | 同一方法中读取，决定是否显示调试 UI |
| DRUSTVAR_HORROR_DEBUG_CURRENT_ITERATION | 1281 | 同一方法中读取，作为进度分子 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 未设置，或无正在进行的生成过程（此时 CURRENT_ITERATION 也应为 0） |
| >0 | 生成过程的最大迭代次数 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 值由谁设置、何时设置 | 客户端代码中未找到 SetTag 调用 | 服务端逻辑 |
| 2 | 最大迭代数由什么决定（法术数据？遭遇战配置？） | 客户端 C# 中无相关逻辑 | 服务端逻辑 |
| 3 | 是否有卡牌携带此 tag | CARD_TAG.json 中 0 条记录 | 无 |
