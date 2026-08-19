# DRUSTVAR_HORROR_DEBUG_CURRENT_SPELL_DATABASE_ID (1280)

## 机制

这是一个客户端调试 tag，用于 Drustvar Horror 游戏模式的开发调试。它标记当前正在生成的 Horror 生物所使用的法术 database ID。

在 `DrustvarHorrorDebugManager.Update()` 中，游戏每帧从友好方 Player entity 读取此 tag 的值。若值为 0（默认），调试 UI 不显示。若值非零，则通过 `DefLoader` 查找该 database ID 对应的 `EntityDef`，获取其名称后显示在屏幕调试文字中。

**值的来源**：未确认——客户端代码中未找到 `SetTag` 调用（仅在 `DrustvarHorrorDebugManager.cs` 中读取）。值很可能由服务端在特定 PvE 遭遇战中设置到 Player entity 上。

**类型**：数值（database ID 引用）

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

此方法是三个 DRUSTVAR_HORROR_DEBUG tag 的唯一消费端。三个 tag 协同工作：`CURRENT_SPELL_DATABASE_ID` 提供法术引用，`CURRENT_ITERATION` 和 `MAX_ITERATIONS` 显示生成进度。整段代码仅在生产构建的 public 版本之外运行（`IsPublic()` 检查）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DRUSTVAR_HORROR_DEBUG_CURRENT_ITERATION | 1281 | 同一方法中读取，显示当前迭代编号 |
| DRUSTVAR_HORROR_DEBUG_MAX_ITERATIONS | 1283 | 同一方法中读取，显示最大迭代数 |

## 值语义

**类型**：数值（database ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无正在进行的 Horror 生成，调试 UI 不显示 |
| >0 | 正在生成 Horror，值为当前使用的法术 EntityDef database ID |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 值由谁设置、何时设置 | 客户端代码中未找到 SetTag 调用；仅在 DrustvarHorrorDebugManager.cs 中 GetTag 读取 | 服务端逻辑；可能在特定 PvE 遭遇战 power 脚本中设置 |
| 2 | 该 game mode 的具体规则和 Horror 生成逻辑 | 客户端 C# 中无对应 gameplay 逻辑 | 服务端逻辑 |
| 3 | 是否有卡牌携带此 tag | CARD_TAG.json 中 0 条记录；debug tag 不出现在卡牌静态数据中属预期行为——值在运行时由服务端设置到 Player entity 上 | 无 |
