# PLAYER_LEADERBOARD_PLACE (1373)

## 机制

此 tag 用于战棋模式（Battlegrounds），记录玩家在当前对局中的排行榜名次。设置在玩家/英雄实体上，客户端消费此值来决定战棋酒馆阶段的语音台词和排行榜显示。

两个消费场景：
1. **ChoiceCardMgr 酒馆 VO 选择**：英雄的 PLAYER_LEADERBOARD_PLACE 值决定播放哪种语音——第 1 名播放"领先"台词，第 2-4 名播放"胜利"台词，第 5 名及以后播放"落后"台词。
2. **Entity 实时排行榜**：`InitRealTimeValues` 中将此 tag 的值写入 `SetRealTimePlayerLeaderboardPlace`，用于 UI 实时显示排名。

### 值的来源

CARD_TAG 中无记录（0 条）。值由服务端在每轮战斗结束后根据实际排名推送更新。

### 生命周期

服务端每轮战棋战斗结束后更新此 tag 值，客户端在初始化和后续 tag 变更时接收。对局中值会动态变化。

## 代码引用

### ChoiceCardMgr.cs — 酒馆 VO 选择（行：1239-1251）
```csharp
int tag = hero.GetTag(GAME_TAG.PLAYER_LEADERBOARD_PLACE);
if (tag == 1)
{
    voLine = this.m_shopChoice.GetGuideConfig().GetRandomPostShopIsFirstLine();
}
else if (tag <= 4)
{
    voLine = this.m_shopChoice.GetGuideConfig().GetRandomPostShopWinLine();
}
else
{
    voLine = this.m_shopChoice.GetGuideConfig().GetRandomPostShopLoseLine();
}
```
根据英雄的排行榜名次选择对应语音：第 1 名用"第一"线，前 4 名用"胜利"线，其余用"落后"线。

### Entity.cs — `InitRealTimeValues()`（行：2930-2934）
```csharp
if (name == GAME_TAG.PLAYER_LEADERBOARD_PLACE)
{
    this.SetRealTimePlayerLeaderboardPlace(tag.Value);
    continue;
}
```
在对局初始化时接收服务端推送的 tag 值，设置实时排行榜名次。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_TECH_LEVEL | 1370 | 同一 tag 处理分支——战棋玩家的酒馆等级 |
| BACON_WON_LAST_COMBAT | 1398 | 同类 VO 选择逻辑——决定战后语音的另一个维度 |

## 值语义

**类型**：数值（排名）

| 值 | 含义 |
|----|------|
| 1 | 当前排名第一 |
| 2-4 | 当前排名前四（"胜利区"） |
| 5+ | 当前排名第五及以后（"落后区"） |
| 0 或未设置 | 排名未确定 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 排名阈值（1/4）是否硬编码还是可配置 | ChoiceCardMgr 中硬编码 `tag == 1` 和 `tag <= 4` | 阈值直接写在代码中，未见配置读取 |
