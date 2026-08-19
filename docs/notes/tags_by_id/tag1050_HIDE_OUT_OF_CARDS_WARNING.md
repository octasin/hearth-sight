# HIDE_OUT_OF_CARDS_WARNING (1050)

## 机制

抑制"牌库为空"的语音/情绪提示。挂载在 GameEntity 上，布尔型 tag。

ZoneDeck.UpdateDeckStateEmotes() 中检查此 tag：若 GameEntity 拥有此 tag，直接 return 跳过无牌警告逻辑；否则当牌库数量归零时触发对应的英雄表情/语音提示。HasTag 为真时跳过所有情绪提示（牌库无论空与非空均不触发），而非仅在牌库为空时生效。

### 值的来源

服务端设置。客户端代码中未找到 SetTag 调用。

### 生命周期

对局期间由服务端控制。通常在特殊游戏模式（如谜题模式、某些冒险关）中设置为真，避免不合场景的无牌警告干扰游戏体验。

## 代码引用

### ZoneDeck.cs — `UpdateDeckStateEmotes()`（行：447-469）
```csharp
private void UpdateDeckStateEmotes()
{
    if (!GameState.Get().IsPastBeginPhase())
    {
        return;
    }
    if (this.m_suppressEmotes)
    {
        return;
    }
    if (GameState.Get().GetGameEntity().HasTag(GAME_TAG.HIDE_OUT_OF_CARDS_WARNING))
    {
        return;
    }
    int count = this.m_cards.Count;
    if (count <= 0 && !this.m_warnedAboutNoCards)
    {
        this.m_warnedAboutNoCards = true;
        this.m_warnedAboutLastCard = true;
        // ... 触发无牌情绪提示 ...
    }
    // ... last card warning ...
}
```
三层守卫：对局未开始 → 返回；m_suppressEmotes 已设 → 返回；GameEntity 有 HIDE_OUT_OF_CARDS_WARNING → 返回。只有三层都通过，才检查牌库数量并触发情绪提示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SUPPRESS_JOBS_DONE_VO | 1055 | 同功能：抑制游戏语音，tag ID 相邻（1050/1055） |
| SUPPRESS_ALL_SUMMON_VO | 1458 | 同功能：抑制召唤语音提示 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常行为——牌库为空时触发对应语音/表情提示 |
| 1 | 抑制无牌提示——牌库为空时静默 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 服务端在哪些游戏模式下设置此 tag | 无服务端代码 | 与 SUPPRESS_JOBS_DONE_VO(1055)、PUZZLE_MODE(1073) 等 puzzle/特殊模式 tag 相邻，可能在特殊模式中统一设置以净化 UI 体验 |
| 2 | m_suppressEmotes 与 HIDE_OUT_OF_CARDS_WARNING 的关系——两者都在 UpdateDeckStateEmotes 中检查，客户端为何需要两个抑制层级 | ZoneDeck 的内部实现不可得 | m_suppressEmotes 可能是临时的客户端侧标记，而 HIDE_OUT_OF_CARDS_WARNING 是服务端驱动的 |
