# BACON_WON_LAST_COMBAT (1422)

## 机制

此 tag 标记战棋玩家上一场战斗是否获胜。设置在 Player 实体上，值为 0 表示上一场输了，非 0（通常为 1）表示赢了。

客户端仅在 ChoiceCardMgr 的酒馆 VO 选择中使用此 tag：在进入酒馆阶段时，若 `BACON_WON_LAST_COMBAT == 0`（上一场输了），播放"战后失败"语音；否则播放"战后胜利"语音。这与基于 `PLAYER_LEADERBOARD_PLACE` 排名的 VO 选择是独立的两个分支。

### 值的来源

CARD_TAG 中无记录（0 条）。值由服务端在每轮战斗结束后根据战斗结果设置。

### 生命周期

每轮战斗结束后服务端更新。下一次战斗结束后再次更新（胜→可能继续为胜或变为负）。

## 代码引用

### ChoiceCardMgr.cs — 酒馆 VO 选择（行：1253-1260）
```csharp
else if (friendlySidePlayer.GetTag(GAME_TAG.BACON_WON_LAST_COMBAT) == 0)
{
    voLine = this.m_shopChoice.GetGuideConfig().GetRandomPostCombatLoseLine();
}
else
{
    voLine = this.m_shopChoice.GetGuideConfig().GetRandomPostCombatWinLine();
}
```
根据 BACON_WON_LAST_COMBAT 值选择战后语音：0 = 失败语音，非 0 = 胜利语音。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_LEADERBOARD_PLACE | 1373 | 同一 VO 选择逻辑中——基于排名的语音选择与基于胜负的选择是两个独立分支 |

## 值语义

**类型**：布尔（作为数值比较）

| 值 | 含义 |
|----|------|
| 0 | 上一场战斗失败 |
| 1（或非 0） | 上一场战斗获胜 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 此 tag 除了 VO 选择外是否有其他用途 | 客户端仅在 ChoiceCardMgr 中找到一处 GetTag 消费 | tag_usage_index 仅列出此文件 |
| 2 | 落单玩家（无对手）的战斗结果如何判定 | 客户端无相关逻辑 | 落单玩家可能自动判胜或跳过战斗 |
