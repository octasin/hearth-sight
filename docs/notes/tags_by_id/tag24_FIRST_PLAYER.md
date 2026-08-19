# FIRST_PLAYER (24)

## 机制

标记先手玩家。挂载在 `Player` 实体上，整个对局固定不变。值为 1 表示该玩家是先手方（即第 1 回合先行动的玩家）。

FIRST_PLAYER 与 CURRENT_PLAYER 不同——CURRENT_PLAYER 随回合切换变化，FIRST_PLAYER 在对局开始时确定后不再改变。

FIRST_PLAYER 影响关键游戏机制：
- **起手手牌数**：先手 3 张，后手 4 张
- **幸运币**：后手玩家获得幸运币（The Coin）
- **某些卡牌效果**：如"如果你先手，则..."

### 值的来源

对局开始时由服务端随机分配后设定。CARD_TAG 中无记录（0 条）。

### 生命周期

对局开始时设定一次，整个对局不变。

## 代码引用

### GAME_TAG.cs — enum 定义（行：189）
```csharp
// Token: 0x040109D4 RID: 68052
FIRST_PLAYER = 24,
```

### Card.cs — 幸运币相关逻辑
```csharp
if (controller.IsOpposingSide() && this == this.m_zone.GetLastCard() && !controller.HasTag(GAME_TAG.FIRST_PLAYER))
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_PLAYER | 23 | 当前行动玩家（随回合变化） |
| TURN | 20 | 回合计数 |
| PLAYER_ID | 30 | 玩家身份标识 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 后手玩家 |
| 1 | 先手玩家 |

CARD_TAG 中无记录。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | FIRST_PLAYER 分配的随机逻辑 | 服务端逻辑 | Card.cs 中的 HasTag 为消费端 |
