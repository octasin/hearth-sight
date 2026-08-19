# ATK (47)

## 机制

此 tag 记录一个实体的攻击力值。与 HEALTH (45) 并列为炉石最基础的实体属性。实体被创建时从卡牌定义（EntityDef）中读取初始攻击力，对局中可被光环、buff、附魔等效果动态修改。

从 CARD_TAG 数据看（11496 条记录，各种值从 0 到数十不等），几乎所有随从和武器实体都有此属性。

客户端在 `OnTagChanged` 中收到 ATK 变化通知后，立即通过 `SetRealTimeAttack()` 更新实体的实时攻击力显示（包括攻击力数字变化、绿色 buff 高亮等视觉效果）。ATK 被列入法术回溯（Rewind）的快照列表——当法术动画回滚时需要恢复原来的攻击力值。

### 值的来源

初始化时从 EntityDef 中读取卡牌定义值。对局中由服务端通过光环、buff、附魔效果动态修改。写入方主要为服务端。

### 生命周期

- **写入时机**：实体创建时初始化为卡牌定义值；对局中受到 buff/debuff/光环影响时修改
- **读取时机**：`GetCurrentAttack()` 查询当前攻击力时读取；`OnTagChanged()` 收到变化时更新视觉；法术回溯时从快照恢复
- **变化性**：对局中频繁变化（受光环、buff、武器耐久消耗等影响）

## 代码引用

### Entity.cs — 实体初始化（行：63）
```csharp
base.SetTag(GAME_TAG.ATK, entityDef.GetATK());
base.SetTag(GAME_TAG.HEALTH, entityDef.GetHealth());
base.SetTag(GAME_TAG.COST, entityDef.GetCost());
```
实体创建时 ATK 从卡牌定义对象（EntityDef）中读取初始值。与 HEALTH、COST 一起在 `InitCard()` 中设置。

### Entity.cs — `OnTagChanged()` 攻击力响应（行：149-151）
```csharp
case GAME_TAG.ATK:
    this.SetRealTimeAttack(change.Value);
    return;
```
当 ATK 值变化时，客户端调用 `SetRealTimeAttack()` 立即更新实体的实时攻击力视觉显示（攻击力数字、绿色 buff 高亮等）。与 DAMAGE、HEALTH 并列在同一 switch 分支中。

### RewindGameSpellController.cs — 回溯快照列表（行：193）
```csharp
GAME_TAG.ATK,
```
ATK 是法术回溯时需要保存和恢复的第一个 tag（在快照列表中位置最前），确保法术动画回滚后攻击力显示正确。

### EntityBase.cs — `GetATK()`（行：804-807）
```csharp
public int GetATK()
{
    return this.GetTag(GAME_TAG.ATK);
}
```
客户端通过 `GetATK()` 方法查询实体当前攻击力，内部直接调用 `GetTag(ATK)` 读取 tag 值。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HEALTH | 45 | 同为实体基础属性，一起初始化和展示 |
| DAMAGE | 44 | 与 HEALTH 共同决定实际生命值；OnTagChanged 中同一 switch 分支 |
| COST | 48 | 同为实体基础属性，一起初始化 |
| WINDFURY | 207 | 攻击力决定实际造成伤害——与 WINDFURY 等攻击次数相关 tag 协同 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 攻击力为 0（通常无法攻击，除非有特殊效果） |
| >0 | 攻击力数值（每次攻击造成的伤害基数） |
