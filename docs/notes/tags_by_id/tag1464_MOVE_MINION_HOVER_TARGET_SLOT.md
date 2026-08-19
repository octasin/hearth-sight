# MOVE_MINION_HOVER_TARGET_SLOT (1464)

## 机制

控制移动随从悬浮目标实体所属的槽位编号。该 tag 专门用于 `TAG_CARDTYPE.MOVE_MINION_HOVER_TARGET`（card type 22）类型的实体——这是一种 UI 实体，客户端使用 prefab `Card_Play_MoveMinionHoverTarget.prefab` 渲染。tag 值表示实体应被放置到的槽位索引（1 或 2）。

客户端 `ZoneMoveMinionHoverTarget`（继承自 `Zone`）的 `CanAcceptTags` 方法在判断是否接受一个实体时，要求实体的 `MOVE_MINION_HOVER_TARGET_SLOT` tag 值等于 zone 的 `m_Slot` 字段值，以此将不同槽位的悬浮目标实体路由到对应的 zone。

### 值的来源

dbf 静态数据。当前版本有 4 张卡牌设置了此 tag，值为 1 或 2。

### 生命周期

tag 值在 dbf 中定义，对局中不会变化。客户端在 zone 判定时读取一次（`GetTag`），未发现客户端写入（`SetTag`）路径。

在 Assembly-CSharp 的 4093 个 .cs 文件中搜索 `MOVE_MINION_HOVER_TARGET_SLOT` / `= 1464`，客户端仅找到 `ZoneMoveMinionHoverTarget.cs` 一处消费端引用（`GetTag`）。

## 代码引用

### ZoneMoveMinionHoverTarget.cs — `CanAcceptTags()`（行：13-15）

```csharp
public override bool CanAcceptTags(int controllerId, TAG_ZONE zoneTag, TAG_CARDTYPE cardType, Entity entity)
{
    return base.CanAcceptTags(controllerId, zoneTag, cardType, entity)
        && cardType == TAG_CARDTYPE.MOVE_MINION_HOVER_TARGET
        && entity != null
        && entity.GetTag(GAME_TAG.MOVE_MINION_HOVER_TARGET_SLOT) == this.m_Slot;
}
```

`ZoneMoveMinionHoverTarget` 继承自 `Zone`，带有一个 `m_Slot` 字段。`CanAcceptTags` 方法在判断是否接受一个实体时，额外要求实体的卡牌类型为 `MOVE_MINION_HOVER_TARGET`（card type 22），且其 `MOVE_MINION_HOVER_TARGET_SLOT` tag 值等于 zone 的 `m_Slot`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| 无 | - | 无已知关联 tag |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 1 | 槽位 1 |
| 2 | 槽位 2 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 具体哪些卡牌使用此 tag、对应的游戏效果是什么 | dbf cardId 对应的卡牌名称未查询 | CARD_TAG 记录 4 条，cardId 分别为 70605、59894、59895、104997 |
| 2 | MOVE_MINION_HOVER_TARGET 实体在什么游戏情境下被创建——是玩家拖拽随从时的悬浮指示器、选择目标箭头，还是其他交互 | 客户端 C# 中仅找到 zone 接受判定逻辑（`CanAcceptTags`）和 actor prefab 引用（`ActorNames.cs`），未找到创建/销毁该类型实体的代码 | 相关逻辑可能在服务端或 Unity prefab 行为中 |
| 3 | 两个槽位的使用场景——什么情况下用槽位 1 vs 槽位 2 | 代码中仅展示槽位号匹配逻辑，不解释两个槽位的语义差异 | ZoneMoveMinionHoverTarget 可能有多个实例（不同 m_Slot 值） |
