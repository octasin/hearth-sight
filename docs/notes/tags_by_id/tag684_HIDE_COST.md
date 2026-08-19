# HIDE_COST (684)

## 机制

隐藏费用显示——UI 层标记，单独隐藏实体的法力费用数字。是 HIDE_STATS (402) 的更细粒度替代：HIDE_STATS 隐藏全部数值，HIDE_COST 仅隐藏费用。

### Actor.cs 中的检查

`Actor.UpdateCostText()` 在渲染费用时检查 HIDE_COST：
```csharp
if (this.HasHideStats(entityDef) || entityDef.HasTag(GAME_TAG.HIDE_COST) || ...)
{
    this.m_costTextMesh.Text = "";
    return;
}
```

若 HIDE_COST=1，费用文本框清空——卡牌在场上/手牌中不显示任何法力费用数字。

### 战棋中的费用隐藏

在酒馆战棋中，费用是否显示还受 UseTechLevelManaGem 影响（酒馆等级代替法力费用）。`Actor.UpdateCostText()` 中有专门的战棋逻辑分支。

### 星舰特殊处理

HistoryCard.cs 中星舰实体强制设置 HIDE_COST=1 和 HIDE_STATS=0，即星舰只隐藏费用但显示其他数值。

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 2120 条记录——大量卡牌有此标记，distinct values: [0,1,2,100]。值 2 和 100 可能是特定 UI 模式下的位掩码值。

### 生命周期

- 对局开始：从 dbf 初始化
- 客户端：Actor.cs 渲染费用时检查

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
HIDE_COST = 684,
```

### Actor.cs — UpdateCostText 检查
```csharp
if (this.HasHideStats(entityDef) || entityDef.HasTag(GAME_TAG.HIDE_COST) 
    || (entityDef.IsCardButton() && entityDef.HasTriggerVisual() ...)
{
    this.m_costTextMesh.Text = "";
    return;
}
```

### HistoryCard.cs — 星舰特殊处理
```csharp
if (this.m_entity != null && this.m_entity.IsStarship())
{
    this.m_entity.SetTag(GAME_TAG.HIDE_COST, 1);
    this.m_entity.SetTag(GAME_TAG.HIDE_STATS, 0);
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDE_STATS | 402 | 隐藏全部数值——HIDE_COST 是更细粒度的单独控制 |
| COST | 48 | 费用——HIDE_COST 隐藏的就是此值的显示 |
| HIDE_ATTACK | 683 | 隐藏攻击力——平行的单独控制 tag |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 正常显示费用 |
| 1 | 隐藏费用 |
| 2 | 可能的位掩码变体 |
| 100 | 可能的位掩码变体 |

dbf 中 2120 条记录，distinct values: [0,1,2,100]。

## 未确认汇总

无。Actor.cs 和 HistoryCard.cs 完整覆盖了消费端。
