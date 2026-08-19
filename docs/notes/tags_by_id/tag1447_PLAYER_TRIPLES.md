# PLAYER_TRIPLES (1447)

## 机制

此 tag 记录战棋玩家在本局中已完成的"三连"（triple）次数。设置在玩家的英雄实体上，值为已获得的三连随从数量。

消费场景：
1. **PlayerLeaderboardPlayerOverlay**：在玩家排行榜浮层中，通过 `GetTag(PLAYER_TRIPLES)` 获取玩家的三连计数，与面板缓存的计数值比较，判断是否需要刷新显示。

在 Entity.cs 的 `OnTagChanged` 中，此 tag 作为 tag 处理链的一个分支节点出现，说明服务端通过 tag 变更推送更新此值。

### 值的来源

CARD_TAG 中无记录（0 条）。值由服务端在每次玩家完成三连时递增更新。客户端仅消费不写入。

### 生命周期

对局开始时初始化为 0。每次玩家完成三连时服务端递增。对局中只增不减。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — 三连计数显示（行：157-166）
```csharp
int num = 0;
int tag = this.HeroEntity.GetTag(GAME_TAG.PLAYER_ID);
if (GameState.Get().GetPlayerInfoMap().ContainsKey(tag) && 
    GameState.Get().GetPlayerInfoMap()[tag].GetPlayerHero() != null)
{
    num = GameState.Get().GetPlayerInfoMap()[tag].GetPlayerHero().GetTag(GAME_TAG.PLAYER_TRIPLES);
}
if (this.m_recentCombatsPanel.GetTripleCount() == num)
{
    return false;
}
```
从玩家英雄实体读取 PLAYER_TRIPLES 值，与面板当前缓存值比较，决定是否刷新显示。

### Entity.cs — tag 变更处理链（行：305）
```csharp
else if (tag != GAME_TAG.PLAYER_TRIPLES)
{
    // ... 继续处理其他 tag
}
```
在 `OnTagChanged` 的 tag 处理链中作为分支节点，说明服务端可推送此 tag 的变更。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYER_ID | 30 | 同方法中使用——通过 PLAYER_ID 查找对应玩家信息 |
| PLAYER_TECH_LEVEL | 1370 | 同期战棋玩家属性——酒馆等级 |

## 值语义

**类型**：数值（三连计数）

| 值 | 含义 |
|----|------|
| 0 | 尚未完成任何三连 |
| 1+ | 已完成的三连次数 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 三连计数的上限 | 客户端无限制逻辑 | 战棋中受限于随从池和回合数 |
| 2 | 此 tag 除了排行榜显示外是否有其他用途 | 客户端仅找到此一处消费 | 服务端可能用于成就或奖励判定 |
