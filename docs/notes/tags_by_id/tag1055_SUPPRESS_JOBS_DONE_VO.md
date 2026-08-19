# SUPPRESS_JOBS_DONE_VO (1055)

## 机制

抑制"回合结束"按钮的音效（VO = VoiceOver）。挂载在 GameEntity 上，布尔型 tag。

EndTurnButton 在设置回合结束按钮状态时检查此 tag：在非等待（non-waiting）状态下且未播放过本回合的 NMP（No More Plays）音效时，如果 GameEntity 没有此 tag，则播放回合结束音效（PlayEndTurnSound）；如果 GameEntity 拥有此 tag，则跳过音效不播放。

与 HIDE_OUT_OF_CARDS_WARNING (1050) 功能相似——两者都是抑制特定场景下的语音/提示，tag ID 相邻（1050/1055），均挂载在 GameEntity 上。

### 值的来源

服务端设置。客户端代码中未找到 SetTag 调用。

### 生命周期

对局期间由服务端控制。在每个己方回合中，EndTurnButton 首次设置 NMP 状态时检查一次（m_playedNmpSoundThisTurn 为 false 时），检查后即设置 m_playedNmpSoundThisTurn = true，同一回合不再重复检查。

## 代码引用

### EndTurnButton.cs — 设置回合结束按钮状态时的 VO 检查（行：658-662）
```csharp
if (!this.m_playedNmpSoundThisTurn
    && !GameState.Get().GetGameEntity().HasTag(GAME_TAG.SUPPRESS_JOBS_DONE_VO))
{
    this.m_playedNmpSoundThisTurn = true;
    base.StartCoroutine(this.PlayEndTurnSound());
}
```
两个条件：本回合尚未播放 NMP 音效，且 GameEntity 没有 SUPPRESS_JOBS_DONE_VO tag。同时满足时播放结束回合音效并标记已播放。任一条件不满足则静默跳过。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_OUT_OF_CARDS_WARNING | 1050 | 同功能类型：抑制特定语音提示，tag ID 相邻 |
| SUPPRESS_ALL_SUMMON_VO | 1458 | 同功能类型：抑制召唤语音提示 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常行为——回合结束 NMP 状态时播放"回合结束"音效 |
| 1 | 抑制——回合结束 NMP 状态时不播放音效 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 服务端在哪些游戏模式下设置此 tag | 无服务端代码 | 与 HIDE_OUT_OF_CARDS_WARNING(1050)、BLOCK_ALL_INPUT(1071)、PUZZLE_MODE(1073) 等特殊模式 tag 相邻，暗示在 puzzle/冒险模式中统一设置以净化 UI 体验 |
| 2 | PlayEndTurnSound 的具体音频内容 | 协程内部实现细节 | 猜测是 innkeeper "Jobs done!" 或类似语音，但从 tag 名 "SUPPRESS_JOBS_DONE_VO" 推断 |
