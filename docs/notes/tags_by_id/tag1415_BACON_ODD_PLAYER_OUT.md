# BACON_ODD_PLAYER_OUT (1415)

## 机制

此 tag 标记战棋（Battlegrounds）中的"落单玩家"——当对局存活玩家数为奇数时，有一个玩家没有直接对手，此 tag 标记该玩家。

两个消费场景：
1. **PlayerLeaderboardTeam 奇兵特效**：在排行榜团队显示中，如果下一轮对手是落单玩家（该玩家有此 tag），则在排行榜卡片上播放"奇兵"视觉特效（BACON_ODD_PLAYER spell）。
2. **TB_BaconShop 自定义 AI 英雄**：`IsCustomGameModeAIHero()` 判断当前是否处于商店阶段或玩家为落单玩家——落单玩家被视为"自定义游戏模式 AI 英雄"，影响名字显示和计时器文本。

### 值的来源

CARD_TAG 中无记录（0 条）。值由战棋服务端在对局匹配阶段设置到 Player 实体上。每轮战斗匹配后更新。

### 生命周期

每轮战斗匹配时服务端重新计算：奇数玩家数时指定一人为落单玩家，设置此 tag。下一轮匹配时可能清除或更换目标。

## 代码引用

### PlayerLeaderboardTeam.cs — `UpdateOddPlayerOutFx()`（行：91-114）
```csharp
public void UpdateOddPlayerOutFx(bool isNextOpponent, int primaryPlayerId)
{
    if (!this.HasBeenShown())
    {
        return;
    }
    bool flag = isNextOpponent && GameState.Get().GetFriendlySidePlayer().HasTag(GAME_TAG.BACON_ODD_PLAYER_OUT);
    if (flag && !this.m_isShowingOddPlayerFx)
    {
        this.m_isShowingOddPlayerFx = true;
        using (List<PlayerLeaderboardCard>.Enumerator enumerator = this.Members.GetEnumerator())
        {
            while (enumerator.MoveNext())
            {
                PlayerLeaderboardCard playerLeaderboardCard = enumerator.Current;
                Card card = playerLeaderboardCard.Entity.GetCard();
                if (!(card == null))
                {
                    Spell spell = playerLeaderboardCard.m_tileActor.GetSpell(SpellType.BACON_ODD_PLAYER);
                    if (playerLeaderboardCard.Entity.GetTag(GAME_TAG.PLAYER_ID) != primaryPlayerId)
                    {
                        spell = playerLeaderboardCard.m_tileActor.GetSpell(SpellType.BACON_ODD_PLAYER_TEAMMATE);
                    }
                    spell.AddTarget(card.gameObject);
```
若下一轮对手是落单玩家且己方有此 tag，在排行榜上播放特殊视觉特效标记"奇兵"对战。

### TB_BaconShop.cs — `IsCustomGameModeAIHero()`（行：2112-2115）
```csharp
private bool IsCustomGameModeAIHero()
{
    return this.IsShopPhase() || GameState.Get().GetFriendlySidePlayer().HasTag(GAME_TAG.BACON_ODD_PLAYER_OUT);
}
```
落单玩家被视为"自定义游戏模式 AI 英雄"——影响名字横幅和倒计时文本的显示方式。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_IS_KEL_THUZAD | 1423 | 相关——克尔苏加德英雄在战棋中是常驻"落单"角色，其代码也调用 SetOddManOutOpponentHero |
| PLAYER_ID | 30 | 同方法中使用——用于区分主玩家和队友 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或未设置 | 不是落单玩家，有正常对手 |
| 1 | 当前轮次为落单玩家（无直接对手） |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 落单玩家的具体匹配规则（如何选定谁落单） | 客户端仅 HasTag 消费 | 服务端匹配逻辑 |
| 2 | tag 是否每轮都会被清除和重设 | 客户端仅消费，无生命周期管理代码 | 从每轮匹配的机制推断 |
