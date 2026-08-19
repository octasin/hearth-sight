# COST (48)

## 机制

此 tag 记录一个实体的法力值消耗。与 ATK (47)、HEALTH (45) 并列为炉石最基础的实体属性。实体被创建时从卡牌定义（EntityDef）中读取初始费用，对局中可被减费/加费效果动态修改。

客户端在 `OnTagChanged` 中收到 COST 变化通知后，立即通过 `SetRealTimeCost()` 更新实体的实时费用显示（包括卡牌上的法力水晶数字变化、绿色/红色费用变化着色等视觉效果）。COST 也被用于卡牌收藏管理界面——筛选、排序、费用曲线展示等功能都依赖此 tag。

### 值的来源

初始化时从 EntityDef 中读取卡牌定义值。对局中由服务端通过减费/加费效果（如"本回合法力值消耗减少"、"费用增加"类效果）动态修改。

### 生命周期

- **写入时机**：实体创建时初始化为卡牌定义值；对局中受到减费/加费效果影响时修改
- **读取时机**：`GetCost()` 查询当前费用时读取；`OnTagChanged()` 收到变化时更新视觉；卡牌收藏界面展示费用
- **变化性**：对局中可能频繁变化（减费效果、光环等），甚至可变为负值或为零

## 代码引用

### Entity.cs — 实体初始化（行：65）
```csharp
base.SetTag(GAME_TAG.ATK, entityDef.GetATK());
base.SetTag(GAME_TAG.HEALTH, entityDef.GetHealth());
base.SetTag(GAME_TAG.COST, entityDef.GetCost());
```
实体创建时 COST 从卡牌定义对象（EntityDef）中读取初始值。与 ATK、HEALTH 一起在 `InitCard()` 中设置。

### Entity.cs — `OnTagChanged()` 费用响应（行：152-154）
```csharp
case GAME_TAG.COST:
    this.SetRealTimeCost(change.Value);
    return;
```
当 COST 值变化时，客户端调用 `SetRealTimeCost()` 立即更新实体的实时法力水晶显示。与 DAMAGE、HEALTH、ATK 并列在同一 switch 分支中。

### EntityBase.cs — `GetCost()`（行：810-813）
```csharp
public int GetCost()
{
    return this.GetTag(GAME_TAG.COST);
}
```
客户端通过 `GetCost()` 方法查询实体当前费用。

### RewindGameSpellController.cs — 回溯快照列表
```csharp
GAME_TAG.COST,
```
COST 被列入法术回溯时需要保存和恢复的 tag 列表，确保法术动画回滚后费用显示正确。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ATK | 47 | 同为实体基础属性，一起初始化 |
| HEALTH | 45 | 同为实体基础属性，一起初始化 |
| ZONE | 49 | OnTagChanged 中同一 switch 分支的相邻处理（COST→ZONE） |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 费用为 0（免费打出） |
| >0 | 法力值消耗 |
| <0 | 可能为负（某些减费效果叠加） |
