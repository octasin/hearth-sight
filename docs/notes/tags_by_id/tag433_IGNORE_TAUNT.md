# IGNORE_TAUNT (433)

## 机制

无视嘲讽——攻击者可以绕过敌方嘲讽随从的保护，直接选择任何合法攻击目标。此 tag 存储在攻击者实体上（随从或英雄），控制攻击目标选择的合法性判定。

### 攻击目标选择流程

InputManager 在选择攻击目标时的逻辑：
1. 玩家点击己方随从/英雄（设为候选攻击者）
2. 若攻击者**没有** IGNORE_TAUNT，游戏高亮敌方嘲讽随从（ShowEnemyTauntCharacters）
3. 若攻击者**有** IGNORE_TAUNT，跳过嘲讽高亮——所有敌方目标均为可选

### IsTauntIgnored 方法

`Entity.IsTauntIgnored()` 检查**对手玩家**（而非攻击者自身）是否有 IGNORE_TAUNT：
```csharp
public bool IsTauntIgnored()
{
    global::Player firstOpponentPlayer = GameState.Get().GetFirstOpponentPlayer(this.GetController());
    return firstOpponentPlayer != null && firstOpponentPlayer.HasTag(GAME_TAG.IGNORE_TAUNT);
}
```

注意：此方法从**防守方实体**的视角调用，检查的是攻击方的 IGNORE_TAUNT 状态。由于 IGNORE_TAUNT 挂在攻击者身上，此方法的意思是"攻击我的对手是否忽略了嘲讽"。

### 值的来源

运行时由效果设定——某些卡牌效果或英雄技能可以赋予 IGNORE_TAUNT。CARD_TAG 中无记录（0 条）。

### 生命周期

- 效果赋予：某些卡牌打出后 SET IGNORE_TAUNT=1 给攻击者
- 持续期间：该实体所有攻击均绕过嘲讽
- 清除：效果结束后重置为 0

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
IGNORE_TAUNT = 433,
```

### Entity.cs — 检查攻击者是否忽略嘲讽
```csharp
public bool IsTauntIgnored()
{
    global::Player firstOpponentPlayer = GameState.Get()
        .GetFirstOpponentPlayer(this.GetController());
    return firstOpponentPlayer != null 
        && firstOpponentPlayer.HasTag(GAME_TAG.IGNORE_TAUNT);
}
```

### InputManager.cs — 攻击目标选择时跳过嘲讽高亮
```csharp
if (!clickedEntity.HasTag(GAME_TAG.IGNORE_TAUNT))
{
    this.m_gameState.ShowEnemyTauntCharacters();
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAUNT | 190 | 嘲讽——IGNORE_TAUNT 所对抗的机制 |
| CANT_ATTACK | 227 | 禁止攻击——与目标选择平行的另一个攻击限制 |
| STEALTH | 191 | 潜行——另一个影响目标选择的 tag（潜行随从不可被指定） |
| CHARGE | 197 | 冲锋——攻击能力的前置条件，与 IGNORE_TAUNT 协同决定攻击可行性 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常——受嘲讽随从保护限制 |
| 1 | 无视嘲讽——可绕过嘲讽直接攻击任何目标 |

CARD_TAG 中无记录。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | SET 端代码——哪个效果/卡牌负责 SetTag(IGNORE_TAUNT, 1) | 客户端仅查到 HasTag 查询端（Entity.cs）和 InputManager.cs 消费端 | 可能由服务端效果逻辑设定 |
