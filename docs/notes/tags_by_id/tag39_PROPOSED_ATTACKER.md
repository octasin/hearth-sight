# PROPOSED_ATTACKER (39)

## 机制

此 tag 在战斗提议阶段标记被提议为攻击者的实体。当游戏处理攻击宣言时，服务端将要攻击的实体 ID 写入 `PROPOSED_ATTACKER`，将要被攻击的实体 ID 写入 `PROPOSED_DEFENDER`。客户端的 PowerTaskList 在 `DetermineAttackType()` 中读取这两个 tag 获取攻击双方实体，用于判定攻击类型（如常规攻击、英雄攻击等）。

此 tag 的值是一个实体引用（Entity ID），在每次攻击提案时由服务端写入，客户端读取后用于攻击类型判定和后续结算流程。

### 值的来源

由服务端在攻击宣言阶段写入。写入方未在客户端代码中——客户端仅读取此值。

### 生命周期

- **写入时机**：攻击提案阶段，服务端确定攻击者和防御者后写入
- **读取时机**：`DetermineAttackType()` 在 PowerTaskList 处理攻击时读取
- **变化性**：每次攻击提案时更新，攻击结算后可能被清除或覆盖

## 代码引用

### PowerTaskList.cs — `DetermineAttackType()`（行：1881-1888）
```csharp
private AttackType DetermineAttackType(out AttackInfo info)
{
    info = this.m_attackInfo;
    GameState gameState = GameState.Get();
    GameEntity gameEntity = gameState.GetGameEntity();
    Entity entity = gameState.GetEntity(gameEntity.GetTag(GAME_TAG.PROPOSED_ATTACKER));
    Entity entity2 = gameState.GetEntity(gameEntity.GetTag(GAME_TAG.PROPOSED_DEFENDER));
    AttackType attackType = AttackType.INVALID;
    // ...
```
客户端通过 `gameEntity.GetTag(PROPOSED_ATTACKER)` 读取被提议的攻击者实体 ID，然后通过 `GameState.GetEntity()` 解析为实际 Entity 对象。与 `PROPOSED_DEFENDER` 成对使用。读取到的实体用于后续攻击类型判定（`GetAttackType()` / `m_previous` 历史攻击信息对比）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PROPOSED_DEFENDER | 40 | 成对使用——39 为攻击方，40 为防御方 |

## 值语义

**类型**：引用（Entity ID）

| 值 | 含义 |
|----|------|
| 实体 ID | 指向被提议为攻击者的实体 |
| 0 | 无攻击提案 |
