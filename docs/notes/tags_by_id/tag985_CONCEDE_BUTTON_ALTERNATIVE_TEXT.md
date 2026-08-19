# CONCEDE_BUTTON_ALTERNATIVE_TEXT (985)

> **Tier 1** | `_query_tag_index.py` -- in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -- 0 records | `_query_card_tag.py` -- 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

CONCEDE_BUTTON_ALTERNATIVE_TEXT 控制游戏中投降/离开按钮的显示文本。该 tag 位于 GameEntity 上，GameMenu 通过 `GetTag` 读取其值，并用 switch 分支决定按钮显示的字符串：

- 值 0 → "投降"（GLOBAL_CONCEDE）
- 值 1 → "离开"（GLOBAL_LEAVE）
- 值 2 → "离开教程"（GLOBAL_LEAVE_TUTORIAL）
- 值 3 → "跳过教程"（GLOBAL_SKIP_TUTORIAL）

该 tag 允许不同游戏模式（标准对局、教程、单人冒险）将同一按钮显示为不同的文本标签，而不需要不同的 UI 代码路径。

值的写入方未在客户端代码中暴露——由服务端在不同对局模式下设置。dbf 无记录。

### 值的来源

纯运行时 tag，由服务端根据对局类型写入 GameEntity。dbf 无记录。

### 生命周期

- **写入**：服务端在对局初始化时根据对局模式设置
- **读取**：GameMenu 在渲染投降按钮时读取（每次 UI 刷新时）
- **对局中变化**：推测在对局过程中保持不变（值决定整个对局的按钮标签模式）

## 代码引用

### GameMenu.cs — 投降按钮文本设置（行：608）

```csharp
GameState gameState = GameState.Get();
if (gameState == null)
{
    return;
}
GameEntity gameEntity = gameState.GetGameEntity();
if (gameEntity == null)
{
    return;
}
switch (gameEntity.GetTag(GAME_TAG.CONCEDE_BUTTON_ALTERNATIVE_TEXT))
{
case 0:
    this.m_concedeButton.SetText(GameStrings.Get("GLOBAL_CONCEDE"));
    return;
case 1:
    this.m_concedeButton.SetText(GameStrings.Get("GLOBAL_LEAVE"));
    return;
case 2:
    this.m_concedeButton.SetText(GameStrings.Get("GLOBAL_LEAVE_TUTORIAL"));
    return;
case 3:
    this.m_concedeButton.SetText(GameStrings.Get("GLOBAL_SKIP_TUTORIAL"));
    return;
default:
```

GameMenu 从 GameEntity 读取 tag 值，用 switch 完整覆盖 4 个已知值。每个值映射到一个 GLOBAL_* 字符串键，通过 `GameStrings.Get` 获取本地化文本设置到 concede 按钮上。default 分支（值超出 0-3 范围时的降级行为）未在客户端代码中完整展示。

## 关联 tag

无明确关联 tag。该 tag 独立控制 UI 按钮文本，不与其他游戏逻辑 tag 协同。

## 值语义

**类型**：枚举

| 值 | 含义 |
|----|------|
| 0 | 显示"投降"（GLOBAL_CONCEDE）— 推测用于标准 PvP 对局 |
| 1 | 显示"离开"（GLOBAL_LEAVE）— 推测用于单人冒险/PvE 模式 |
| 2 | 显示"离开教程"（GLOBAL_LEAVE_TUTORIAL）— 推测用于教程模式 |
| 3 | 显示"跳过教程"（GLOBAL_SKIP_TUTORIAL）— 推测用于可跳过的教程 |

dbf 无记录——纯运行时 tag，值由服务端根据对局模式设置。
