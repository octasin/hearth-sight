# PROPOSED_DEFENDER (37)

## 机制

被选为攻击目标的实体——攻击流程中的候选防御者。挂载在 `GameEntity` 上，存储目标实体的 entity ID。

攻击流程时序：
1. 玩家点击己方随从 → PROPOSED_ATTACKER 设置为该随从 ID
2. 玩家点击目标 → PROPOSED_DEFENDER 设置为目标 ID
3. 攻击确认 → ATTACKING / DEFENDING 分别设置为双方
4. 攻击完成 → PROPOSED_* 和 ATTACKING/DEFENDING 清除

PROPOSED_DEFENDER 在攻击确认前是可变的——某些卡牌效果（如误导 Misdirection 奥秘）可以通过修改此 tag 来改变攻击目标。

### 值的来源

运行时由攻击流程设定。CARD_TAG 中无记录（0 条）。

### 生命周期

攻击目标选定后设置，攻击完成后清除。

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
PROPOSED_DEFENDER = 37,
```

### Misdirection.cs — 误导奥秘修改攻击目标
```csharp
Entity entity = gameState.GetEntity(gameEntity.GetTag(GAME_TAG.PROPOSED_DEFENDER));
```

### PowerTaskList.cs — 攻击结算获取防御者
```csharp
global::Entity entity2 = gameState.GetEntity(gameEntity.GetTag(GAME_TAG.PROPOSED_DEFENDER));
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PROPOSED_ATTACKER | 39 | 候选攻击者——攻击流程第 1 步的对称标记 |
| ATTACKING | 38 | 正在攻击——攻击确认后的状态 |
| DEFENDING | 36 | 正在防御——攻击确认后的状态 |

## 值语义

**类型**：引用（entity ID）

| 值 | 含义 |
|----|------|
| 0 | 无候选防御者 |
| N | 目标实体的 entity ID |

## 未确认汇总

| # | 未确认事项 | 原因 |
|---|-----------|------|
| 1 | SET 端代码——哪个方法负责 SetTag(GameEntity, PROPOSED_DEFENDER, targetId) | 未搜索输入处理代码 |
