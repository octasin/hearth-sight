# SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_1 (1328)

## 机制

这是一个 Smart Discover 系统的 debug tag，用于存储和显示被动效果评估（Passive Eval）的第一个结果卡牌 database ID。

在 `SmartDiscoverDebugManager.Update()` 中，处理完主动发现结果（`SMART_DISCOVER_DEBUG_ENTITY_1/2/3`）后，分别读取友好方和对方 Player 的被动评估结果 tag（`PASSIVE_EVAL_RESULT_1/2/3`），通过 `DefLoader` 解析为实体名称，以 "Passive Results for {玩家名}:\n1. {名1}\n2. {名2}\n3. {名3}" 格式显示在屏幕下方。

这说明 Smart Discover 系统有两套评估：主动发现结果（`ENTITY_*` tag）和被动评估结果（`PASSIVE_EVAL_RESULT_*` tag），可能对应不同的游戏场景（如被动宝藏评估 vs 主动发现）。

**值的来源**：未确认——客户端代码中未找到 `SetTag` 调用。值很可能由服务端在被动评估逻辑执行后设置。

**类型**：数值（database ID 引用）

**生命周期**：运行时由服务端设置，客户端在 `Update()` 中每帧读取显示。仅在非 public 构建中生效。

## 代码引用

### SmartDiscoverDebugManager.cs — `GetStringForPassiveResults()`（行：225-267）

```csharp
private string GetStringForPassiveResults(Player player)
{
    if (GameState.Get() == null)
    {
        return "";
    }
    if (player == null)
    {
        return "";
    }
    int tag = player.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_1);
    if (tag == 0)
    {
        return "";
    }
    EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
    string text = "Unknown";
    if (entityDef != null)
    {
        text = entityDef.GetName();
    }
    tag = player.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_2);
    entityDef = DefLoader.Get().GetEntityDef(tag, true);
    string text2 = "Unknown";
    if (entityDef != null)
    {
        text2 = entityDef.GetName();
    }
    tag = player.GetTag(GAME_TAG.SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_3);
    entityDef = DefLoader.Get().GetEntityDef(tag, true);
    string text3 = "Unknown";
    if (entityDef != null)
    {
        text3 = entityDef.GetName();
    }
    return string.Format("Passive Results for {0}:\n1. {1}\n2. {2}\n3. {3}", new object[]
    {
        player.GetName(),
        text,
        text2,
        text3
    });
}
```

此方法从指定 Player 上读取三个 PASSIVE_EVAL_RESULT tag。若 RESULT_1 为 0 则返回空字符串（不显示），否则解析三个结果并格式化返回。每个 Player 独立读取，双方结果分别显示。

### SmartDiscoverDebugManager.cs — `Update()` 中的调用（行：204-221）

```csharp
string text2 = this.GetStringForPassiveResults(friendlySidePlayer);
if (text2 == "")
{
    text2 = this.GetStringForPassiveResults(gameState.GetOpposingSidePlayer());
}
else
{
    string stringForPassiveResults = this.GetStringForPassiveResults(gameState.GetOpposingSidePlayer());
    if (stringForPassiveResults != "")
    {
        text2 = string.Format("{0}\n\n{1}", text2, stringForPassiveResults);
    }
}
if (text2 != "")
{
    Vector3 position2 = new Vector3((float)Screen.width, 0f, 0f);
    DebugTextManager.Get().DrawDebugText(text2, position2, 0f, true, "", null);
}
```

在 `Update()` 中，先获取友好方的被动评估结果，若为空则尝试对方；若双方都有结果则合并显示。输出位置在屏幕下方（y = 0），与主动发现结果显示位置（y = Screen.height）区分。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_2 | 1329 | 同一方法中读取，存储第二个被动评估结果 |
| SMART_DISCOVER_DEBUG_PASSIVE_EVAL_RESULT_3 | 1330 | 同一方法中读取，存储第三个被动评估结果 |
| SMART_DISCOVER_DEBUG_ENTITY_1 | 1318 | 同一 Update() 中先处理的主动发现结果 tag |

## 值语义

**类型**：数值（database ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无被动评估结果，不显示 |
| >0 | 被动评估的第一个结果卡牌的 database ID |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 值由谁设置（服务端逻辑） | 客户端代码中未找到 SetTag 调用 | 服务端被动评估逻辑 |
| 2 | 主动发现和被动评估的区别及触发场景 | 客户端 C# 中无对应 gameplay 逻辑 | 服务端逻辑 |
| 3 | 是否有卡牌携带此 tag | CARD_TAG.json 中 0 条记录；仅在运行时设置在 Player entity 上 | 无 |
