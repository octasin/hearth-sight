# PUZZLE_COMPLETED (984)

> **Tier 1** | `_query_tag_index.py` -- in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` -- 0 records | `_query_card_tag.py` -- 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

PUZZLE_COMPLETED 标记谜题（Puzzle）对局中当前谜题是否已被玩家解出。该 tag 位于 PuzzleController 关联的 puzzle entity 上，通过 `this.GetEntity().HasTag(GAME_TAG.PUZZLE_COMPLETED)` 被读取。这是一个布尔 tag，服务端在玩家完成谜题后设置为 1。

客户端在 PuzzleController 的鼠标悬停逻辑中读取此 tag：未完成时（HasTag 返回 false）弹出谜题 UI 面板；已完成时阻止 UI 弹出。Entity.OnTagChanged 中也有处理——tag 从 0 变为 1 时调用 `OnRealTimePuzzleCompleted`，阻止 EndTurnButton 的输入。

值的写入方未在客户端代码中暴露——由服务端在对局中设置。

### 值的来源

纯运行时 tag，由服务端在谜题完成时写入。dbf 无记录。

### 生命周期

- **写入**：服务端在谜题完成时设置值为 1
- **读取**：PuzzleController 每次鼠标悬停时读取（判定是否显示 UI）、UpdatePuzzleUI 调用时读取（判定是否播放完成特效）、Entity 在 tag 变化时响应
- **对局中变化**：从 0 变为 1（谜题完成），推测对局中仅从 0 变为 1 不再恢复（客户端代码未展示值从 1 变回 0 的场景）

## 代码引用

### Entity.cs — `OnTagChanged()`（行：260）

```csharp
if (tag == GAME_TAG.PUZZLE_COMPLETED)
{
    this.OnRealTimePuzzleCompleted(change.Value);
    return;
}
```

Entity 在 tag 变化时响应：调用 `OnRealTimePuzzleCompleted` 将变更值传递给 PuzzleController。

### PuzzleController.cs — `OnRealTimePuzzleCompleted()`（行：80）

```csharp
public void OnRealTimePuzzleCompleted(int newValue)
{
    if (newValue == 1)
    {
        EndTurnButton endTurnButton = EndTurnButton.Get();
        if (endTurnButton != null)
        {
            endTurnButton.AddInputBlocker();
        }
    }
}
```

当 PUZZLE_COMPLETED 设为 1 时，在 EndTurnButton 上添加输入拦截器——阻止玩家在谜题完成后手动结束回合。

### PuzzleController.cs — `NotifyMousedOver()`（行：52）

```csharp
public void NotifyMousedOver()
{
    if (!this.GetEntity().HasTag(GAME_TAG.PUZZLE_COMPLETED))
    {
        base.StopCoroutine("WaitThenShowPuzzleUI");
        base.StartCoroutine("WaitThenShowPuzzleUI");
    }
}
```

鼠标悬停时的消费代码：如果谜题**未完成**（!HasTag），则启动协程延迟显示谜题 UI。已完成时不显示 UI。

### PuzzleController.cs — `UpdatePuzzleUI()`（行：96）

```csharp
public void UpdatePuzzleUI()
{
    this.UpdateProgressText();
    if (this.GetEntity().HasTag(GAME_TAG.PUZZLE_COMPLETED))
    {
        GameState.Get().SetBusy(true);
        this.m_ProgressUpdateParticles.Stop();
        this.m_ProgressUpdateParticles.Play();
        this.m_spell.ActivateState(SpellStateType.ACTION);
    }
}
```

谜题 UI 更新时的消费代码：如果谜题**已完成**（HasTag），触发完成视觉特效——设置 GameState 为 busy、播放粒子效果、激活 spell 动画。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PREVIOUS_PUZZLE_COMPLETED | 1042 | 枚举定义中相邻；推测与 PUZZLE_COMPLETED 协同管理多阶段谜题——两者具体交互方式未在客户端代码中确认 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 谜题未完成（默认） |
| 1 | 谜题已完成——阻止悬停 UI、阻止结束回合、播放完成特效 |

dbf 无记录——纯运行时 tag。
