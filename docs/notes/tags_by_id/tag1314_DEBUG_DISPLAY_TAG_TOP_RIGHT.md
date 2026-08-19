# DEBUG_DISPLAY_TAG_TOP_RIGHT (1314)

## 机制

这是一个 debug 元 tag —— 它的值是一个 tag ID（而非普通数值），用于在屏幕右上角显示指定 tag 的名称和值。

在 `GameDebugDisplay` 中，游戏遍历所有实体，对每个实体调用 `HandleCornerDisplay`。该方法先检查实体是否有 `DEBUG_DISPLAY_TAG_TOP_RIGHT` tag（`HasTag`），如果有，则将 tag 的值强制转换为 `GAME_TAG` 枚举，再读取该 tag 在实体上的值，最终以 "实体名\nTagName: TagValue" 格式显示在屏幕右上角。

使用方式：开发者在 entity 上设置 `DEBUG_DISPLAY_TAG_TOP_RIGHT = <某 tag ID>`，然后该 entity 在右上角显示那个 tag 的值。`TOP_RIGHT` 和 `BOTTOM_RIGHT` 功能相同，仅显示位置不同——前者在右上角（y = Screen.height - 100），后者在右下角（y = 100）。

**值的来源**：运行时由开发者通过 debug 命令设置。CARD_TAG.json 中无记录。仅在非 public 构建中生效。

**类型**：数值（tag ID 引用）

**生命周期**：运行时设置，仅用于 debug 显示。仅在非 public 构建（`IsPublic() == false`）中有消费代码。

## 代码引用

### GameDebugDisplay.cs — `Update()` 及 entity 遍历（行：111-141）

```csharp
private void Update()
{
    if (HearthstoneApplication.IsPublic())
    {
        return;
    }
    // ... (gameState / entityMap 获取)
```

外层 `Update()` 方法在 public 构建中直接返回，因此此 debug tag 的消费代码仅在内网/开发构建中生效。

### GameDebugDisplay.cs — entity 遍历（行：122-141）

```csharp
Map<int, Entity> entityMap = gameState.GetEntityMap();
string text = "";
string text2 = "";
foreach (KeyValuePair<int, Entity> keyValuePair in entityMap)
{
    Entity value = keyValuePair.Value;
    if (value != null)
    {
        text = this.HandleCornerDisplay(value, GAME_TAG.DEBUG_DISPLAY_TAG_TOP_RIGHT, text);
        text2 = this.HandleCornerDisplay(value, GAME_TAG.DEBUG_DISPLAY_TAG_BOTTOM_RIGHT, text2);
    }
}
if (text != "")
{
    DebugTextManager.Get().DrawDebugText(text, new Vector3((float)Screen.width - 150f, (float)Screen.height - 100f, 0f), 0f, true, "", null);
}
if (text2 != "")
{
    DebugTextManager.Get().DrawDebugText(text2, new Vector3((float)Screen.width - 150f, 100f, 0f), 0f, true, "", null);
}
```

遍历所有 entity，分别检查 `TOP_RIGHT` 和 `BOTTOM_RIGHT` tag。`TOP_RIGHT` 对应的文字显示在右上角（x = 屏幕宽度-150, y = 屏幕高度-100）。

### GameDebugDisplay.cs — `HandleCornerDisplay()`（行：260-288）

```csharp
private string HandleCornerDisplay(Entity ent, GAME_TAG tag, string currentString)
{
    if (ent.HasTag(tag))
    {
        if (currentString != "")
        {
            currentString += "\n";
        }
        GAME_TAG tag2 = (GAME_TAG)ent.GetTag(tag);
        string text = tag2.ToString();
        int num;
        if (!int.TryParse(text, out num))
        {
            text = string.Format("{0}: ", text);
        }
        else
        {
            text = "";
        }
        currentString = string.Format("{0}{1}\n{2}{3}", new object[]
        {
            currentString,
            ent.GetName(),
            text,
            ent.GetTag(tag2)
        });
    }
    return currentString;
}
```

核心逻辑：`DEBUG_DISPLAY_TAG_TOP_RIGHT` 的值被解释为另一个 tag ID（`GAME_TAG` 枚举），然后读取该二级 tag 在 entity 上的值并格式化显示。纯数字型枚举名（如 "48"）不显示标签名；有名字的枚举（如 "ATK"）显示为 "ATK: 值"。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DEBUG_DISPLAY_TAG_BOTTOM_RIGHT | 1313 | 同一遍历循环中处理，显示位置在右下角 |

## 值语义

**类型**：数值（tag ID 引用）

| 值 | 含义 |
|----|------|
| 此 tag 不存在 | 该 entity 不在右上角做额外 debug 显示 |
| tag ID 值（如 48 = ATK） | 显示该 entity 上对应 tag 的名称和值 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 开发者通过什么命令设置这些 debug tag | 客户端代码中未找到 SetTag 调用 | 可能通过 debug console 命令或配置脚本 |
| 2 | 是否有卡牌携带此 tag | CARD_TAG.json 中 0 条记录；debug tag 不出现在静态数据中属预期 | 无 |
