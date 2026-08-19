# DAMAGE (44)

## 机制

此 tag 记录一个实体当前已承受的伤害值。实体实际剩余生命值 = HEALTH (45) - DAMAGE (44) - PREDAMAGE (318)。这是炉石最基础的游戏状态 tag 之一。

每个实体被创建时 DAMAGE 初始化为 0。每当实体受到伤害（来自攻击、法术、英雄技能等），服务端递增此值。客户端在 `OnTagChanged` 中收到 DAMAGE 变化通知后，立即通过 `SetRealTimeDamage()` 更新实体的实时伤害显示（包括血条颜色变化、伤害数字弹出等视觉效果）。

DAMAGE 被列入法术回溯（Rewind）的快照列表——当法术动画回滚时，实体收到的伤害需要恢复原来的值，确保视觉效果与游戏状态一致。

### 值的来源

值由服务端在伤害结算阶段写入。写入方未在客户端代码中——客户端仅读取和响应此值的变化。

### 生命周期

- **写入时机**：实体被创建时初始化为 0；每次受到伤害后服务端递增
- **读取时机**：`GetCurrentHealth()` 每次查询当前生命值时读取；`OnTagChanged()` 收到变化时用于更新视觉；法术回溯时从快照恢复
- **变化性**：对局中单向递增（除非被治疗/复原效果逆转，此时服务端递减此值）

## 代码引用

### Entity.cs — 实体初始化（行：66）
```csharp
base.SetTag(GAME_TAG.ATK, entityDef.GetATK());
base.SetTag(GAME_TAG.HEALTH, entityDef.GetHealth());
base.SetTag(GAME_TAG.COST, entityDef.GetCost());
base.SetTag(GAME_TAG.DAMAGE, 0);
```
实体创建时 DAMAGE 初始化为 0。与 ATK、HEALTH、COST 一起在 `InitCard()` 中设置。

### Entity.cs — `OnTagChanged()` 伤害响应（行：139-143）
```csharp
switch (tag)
{
case GAME_TAG.DAMAGE:
    this.SetRealTimeDamage(change.Value);
    return;
case GAME_TAG.HEALTH:
    // ...
}
```
当 DAMAGE 值变化时，客户端调用 `SetRealTimeDamage()` 立即更新实体的实时伤害视觉效果（血条、伤害数字等）。

### Entity.cs — `GetCurrentHealth()`（行：1756-1758）
```csharp
public int GetCurrentHealth()
{
    return base.GetTag(GAME_TAG.HEALTH) - base.GetTag(GAME_TAG.DAMAGE) - base.GetTag(GAME_TAG.PREDAMAGE);
}
```
客户端通过 `HEALTH - DAMAGE - PREDAMAGE` 计算实体当前生命值。这是客户端获取实时生命值的核心方法。

### RewindGameSpellController.cs — 回溯快照列表（行：191）
```csharp
GAME_TAG.DAMAGE,
```
DAMAGE 被列入法术回溯时需要保存和恢复的 tag 列表。在快照列表中与 ATK、HEALTH 等基础属性相邻。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HEALTH | 45 | 剩余生命值 = HEALTH - DAMAGE - PREDAMAGE |
| PREDAMAGE | 318 | 预设伤害——DAMAGE 之外的额外扣减项 |
| ATK | 47 | 同为实体基础属性，一起初始化 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 未受伤害 |
| >0 | 已承受的伤害值 |
