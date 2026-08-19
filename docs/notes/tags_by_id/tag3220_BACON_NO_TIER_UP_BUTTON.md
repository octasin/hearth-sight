# BACON_NO_TIER_UP_BUTTON (3220)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards
> 🔵 客户端可验证

## 机制

此 tag 标记 Battlegrounds（酒馆战棋）对局中**禁用升本按钮**——从名称推断。当 GameEntity 持有此 tag 时，队友界面中的升本（Tier Up）按钮被隐藏。消费点在 `TeammateGameModeButtonViewer.IsTechLeveLDisabled()`：检查 GameEntity 是否带有此 tag，结合玩家是否已达最高科技等级，决定是否禁用升本按钮。

此 tag 位于 GameEntity 上（对局级别的全局实体）。1 张卡牌在 dbf 中配置了此 tag，值固定为 1（布尔）。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置（1 张卡牌 ID 101992，值 1），或在运行时由服务端设置到 GameEntity。写入方未在客户端代码中暴露。

### 生命周期

客户端在 UI 渲染时读取（`TeammateGameModeButtonViewer` 检查升本按钮状态）。对局中是否可变无法从客户端确认。

## 代码引用

### TeammateGameModeButtonViewer.cs — `IsTechLeveLDisabled()`（行：409-412）

```csharp
private bool IsTechLeveLDisabled()
{
    return GameState.Get() != null && GameState.Get().GetGameEntity() != null && GameState.Get().GetGameEntity().HasTag(GAME_TAG.BACON_NO_TIER_UP_BUTTON);
}
```

检查 GameEntity 是否带有此 tag，返回布尔值表示升本按钮应被禁用。

### TeammateGameModeButtonViewer.cs — `DisableTechButtonIfNeeded()`（行：415-421）

```csharp
private void DisableTechButtonIfNeeded()
{
    if (this.m_tavernButtonDummyActor != null && (this.GetTeammateTechLevelInt() >= this.GetMaxTechLevel() || this.IsTechLeveLDisabled()))
    {
        this.m_tavernButtonDummyActor.gameObject.SetActive(false);
    }
}
```

升本按钮在两个条件下被隐藏：(1) 已达最高科技等级，或 (2) `IsTechLeveLDisabled()` 返回 true（本 tag 存在）。

### GAME_TAG.cs — 枚举定义（行：93）

```csharp
BACON_NO_TIER_UP_BUTTON = 3220,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_MAX_PLAYER_TECH_LEVEL | 1494 | 同方法中读取——与最高科技等级判断并列，共同决定升本按钮状态 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常显示升本按钮（如果未达最高等级） |
| 1 | 禁用升本按钮 |
