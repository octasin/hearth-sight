# ZOMBEAST_DEBUG_CURRENT_BEAST_DATABASE_ID (964)

## 机制

开发调试卷标——Zombeast 生成过程中当前正在处理的野兽 card ID。仅在非公开版本（`!HearthstoneApplication.IsPublic()`）中使用。`ZombeastDebugManager.Update()` 每帧读取此 tag，通过 `DefLoader` 查找对应 EntityDef 获取野兽名称，用于在屏幕上绘制 debug 信息。

三个 ZOMBEAST_DEBUG 系列 tag（Player 级别，读取自 `friendlySidePlayer`）共同显示：
`"Zombeast being generated: {beastName}\nGenerated: {current}/{max}"`

三个 tag 全部为 0 时不显示 debug 信息。

CARD_TAG 中 0 条记录 —— 调试 tag，仅开发环境使用。

### 值的来源

服务端在 Zombeast 生成过程中动态设置。仅供开发调试。

### 生命周期

Zombeast 生成过程中被动态设置/更新。仅非公开版本读取。

## 代码引用

### ZombeastDebugManager.cs — `Update()`（行：21-51）

```csharp
private void Update()
{
    if (HearthstoneApplication.IsPublic()) { return; }
    // ...
    int tag = friendlySidePlayer.GetTag(GAME_TAG.ZOMBEAST_DEBUG_CURRENT_BEAST_DATABASE_ID);
    if (tag == 0) { return; }
    EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
    string arg = entityDef != null ? entityDef.GetName() : "Unknown";
    string text = string.Format("Zombeast being generated: {0}\nGenerated: {1}/{2}", 
        arg, 
        friendlySidePlayer.GetTag(GAME_TAG.ZOMBEAST_DEBUG_CURRENT_ITERATION), 
        friendlySidePlayer.GetTag(GAME_TAG.ZOMBEAST_DEBUG_MAX_ITERATIONS));
    DebugTextManager.Get().DrawDebugText(text, 
        new Vector3(Screen.width, Screen.height, 0f), 0f, true, "", null);
}
```

每帧更新 debug 显示。三个 tag 通过 `GetTag` 从 `friendlySidePlayer` 读取。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZOMBEAST_DEBUG_CURRENT_ITERATION | 965 | 同一 debug 显示中的当前迭代计数 |
| ZOMBEAST_DEBUG_MAX_ITERATIONS | 966 | 同一 debug 显示中的总迭代次数 |

## 值语义

**类型**：数值（card ID / database ID）

| 值 | 含义 |
|----|------|
| 0 | 无 Zombeast 正在生成 |
| N (> 0) | 当前正在处理的野兽的 card/database ID |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | tag 值的设置/更新逻辑——服务端在 Zombeast 生成的哪个阶段更新 | 服务端逻辑，调试 tag | 仅在开发构建中可见 |
