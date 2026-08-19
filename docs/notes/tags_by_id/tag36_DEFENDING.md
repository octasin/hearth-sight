# DEFENDING (36)

## 机制

标记实体正在被攻击——处于防御状态。挂载在战斗中被攻击的实体上，是攻击流程中的关键状态标记。

攻击流程中 DEFENDING 的时序：
1. 攻击者（ATTACKING）发起攻击
2. 防御者（DEFENDING）被确定
3. 攻击确认后，防御者标记 DEFENDING = 1
4. 双方同时造成伤害
5. 攻击完成，DEFENDING 标记清除

DEFENDING 与 ATTACKING 成对使用。DeathSpellController 通过检查两方的 ATTACKING / DEFENDING 状态确认当前战斗双方。

### 值的来源

运行时由攻击流程设定。CARD_TAG 中无记录（0 条）。

### 生命周期

攻击开始时设定为 1，攻击结束后清除为 0。仅在攻击过程中存在。

## 代码引用

### GAME_TAG.cs — enum 定义（行：599）
```csharp
// Token: 0x040109E4 RID: 68068
DEFENDING = 36,
```

### DeathSpellController.cs — 确认防御者身份
```csharp
return attacker.HasTag(GAME_TAG.ATTACKING) && defender.HasTag(GAME_TAG.DEFENDING) && defender.GetTag(GAME_TAG.LAST_AFFECTED_BY) == attacker.GetEntityId();
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ATTACKING | 38 | 正在攻击——攻击流程的对称标记 |
| PROPOSED_DEFENDER | 37 | 候选防御者——攻击目标选定但未确认时 |
| PROPOSED_ATTACKER | 39 | 候选攻击者——攻击发起但未确认时 |
| LAST_AFFECTED_BY | 18 | 最后一个影响此实体的 entity ID——DeathSpellController 用于确认攻击者 |
| CANT_ATTACK | 227 | 禁止攻击——设置后此实体不能成为 ATTACKING |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不在防御状态（正常） |
| 1 | 正在被攻击（防御中） |

CARD_TAG 中无记录。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | DEFENDING 设置和清除的具体代码路径——哪个方法负责 SetTag(DEFENDING, 1/0) | 未逐文件搜索攻击流程代码 | DeathSpellController 中有 HasTag 消费端 |
