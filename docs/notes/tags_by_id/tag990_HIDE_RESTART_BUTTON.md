# HIDE_RESTART_BUTTON (990)

> **Tier 1** | `_query_tag_index.py` -- in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -- 0 records | `_query_card_tag.py` -- 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

HIDE_RESTART_BUTTON 是一个布尔 tag，位于 GameEntity 上，控制对局中"重新开始"按钮的可见性。当 GameEntity 有此 tag 时，GameMenu 的 `ShouldHideRestartButton()` 返回 true，隐藏重新开始按钮。

该 tag 与 CONCEDE_BUTTON_ALTERNATIVE_TEXT (985) 位于同一 GameMenu 方法区域——两者分别在相邻的方法中控制对局内按钮的不同方面（可见性 vs 文本标签）。

值的写入方未在客户端代码中暴露——推测由服务端在特定对局模式下设置（如教程模式不允许重新开始）。dbf 无记录。

### 值的来源

纯运行时 tag，推测由服务端根据对局模式设置。dbf 无记录。

### 生命周期

- **写入**：推测服务端在对局初始化时设置
- **读取**：GameMenu 在渲染按钮时调用 `ShouldHideRestartButton()` 检查
- **对局中变化**：推测在对局过程中保持不变

## 代码引用

### GameMenu.cs — `ShouldHideRestartButton()`（行：592）

```csharp
private bool ShouldHideRestartButton()
{
    GameState gameState = GameState.Get();
    if (gameState == null)
    {
        return false;
    }
    GameEntity gameEntity = gameState.GetGameEntity();
    return gameEntity != null && gameEntity.HasTag(GAME_TAG.HIDE_RESTART_BUTTON);
}
```

消费逻辑简单明确：从 GameState 获取 GameEntity，检查 HasTag。无 GameEntity 时默认不隐藏（返回 false）。紧邻的 `UpdateConcedeButtonAlternativeText()` 方法（行 596）消费 CONCEDE_BUTTON_ALTERNATIVE_TEXT (985)。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CONCEDE_BUTTON_ALTERNATIVE_TEXT | 985 | 同一 GameMenu 中相邻方法，共同控制对局 UI 按钮的行为——一个控制文本标签，一个控制可见性 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| tag 不存在 | 显示重新开始按钮（默认） |
| tag 存在 | 隐藏重新开始按钮 |

消费端通过 `HasTag` 检查 tag 存在性（而非通过 `GetTag` 读取值）。这意味着 tag 的存在本身就是信号——服务端设置此 tag 即触发隐藏行为，移除即恢复显示。具体 tag 值未在客户端消费代码中使用。dbf 无记录——纯运行时 tag。
