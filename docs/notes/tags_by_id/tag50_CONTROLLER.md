# CONTROLLER (50)

## 机制

此 tag 记录一个实体当前由哪个玩家控制。在炉石中，每个实体（随从、英雄、武器等）都有一个控制者——通常是实体所属的玩家。控制者决定该实体为谁而战、对谁造成伤害、触发谁的效果。

此 tag 的值是一个玩家引用（Player ID）。默认情况下，实体由打出它的玩家控制。但某些效果（如"获得一个敌方随从的控制权"）会改变此值——服务端将 CONTROLLER 更新为新玩家的 ID，实体从此为新的控制者而战。

从 CARD_TAG 数据看（0 条记录），CONTROLLER 不是卡牌设计的静态属性——它是运行时动态确定的，不在 dbf 中预设。

### 值的来源

值由服务端在实体创建时分配（通常为实体所属玩家的 ID），对局中可能被控制权转移效果修改。写入方主要为服务端。

### 生命周期

- **写入时机**：实体创建时分配为所属玩家；控制权转移效果触发时更新
- **读取时机**：大量的游戏逻辑需要查询 CONTROLLER 判断阵营（攻击目标、光环范围、效果目标等）；`OnTagChanged()` 中 CONTROLLER 变化触发 UI 更新（如随从边框颜色变化）
- **变化性**：通常不变，但在控制权转移效果下会改变

## 代码引用

### Entity.cs — `OnTagChanged()` 控制器变化响应（行：158-159）
```csharp
case GAME_TAG.CONTROLLER:
    this.m_queuedRealTimeControllerTagChangeCount++;
```
当 CONTROLLER 值变化时，客户端增加实时控制器变化计数——用于批处理多个控制权变化后的 UI 刷新。

### EntityBase.cs — `GetController()`（行：919）
```csharp
public int GetController()
{
    return this.GetTag(GAME_TAG.CONTROLLER);
}
```
客户端通过 `GetController()` 方法查询实体当前控制者。

### ZoneMgr.cs — 区域管理中的控制器判断（多处引用）
控制器是区域管理器（ZoneMgr）中频繁使用的判断条件——决定实体进入哪个玩家的区域（手牌、战场、墓地等）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZONE | 49 | OnTagChanged 中同一 switch 分支的相邻处理 |
| FAKE_CONTROLLER | 2032 | 假控制器——用于视觉欺骗效果 |
| LETTUCE_CONTROLLER | 1653 | 佣兵模式专用控制器变体 |

## 值语义

**类型**：引用（Player ID）

| 值 | 含义 |
|----|------|
| 1 | 由玩家 1 控制 |
| 2 | 由玩家 2 控制 |
| 其他 | 特殊模式中可能有多于 2 个玩家 |
