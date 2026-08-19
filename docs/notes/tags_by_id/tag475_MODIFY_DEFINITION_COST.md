# MODIFY_DEFINITION_COST (475)

## 机制

修改定义费用——MODIFY_DEFINITION_* 系列（ATTACK=473, HEALTH=474, COST=475）中的一个，存储对实体基础定义费用的覆写值。与普通的 COST buff 不同，MODIFY_DEFINITION_COST 修改的是 EntityDef 层面的定义值。

### MODIFY_DEFINITION_* 系列

| Tag | ID | 修改的属性 |
|-----|-----|----------|
| MODIFY_DEFINITION_ATTACK | 473 | 基础攻击力 |
| MODIFY_DEFINITION_HEALTH | 474 | 基础生命值 |
| MODIFY_DEFINITION_COST | 475 | 基础费用 |

### 使用场景：酒馆战棋伙伴

`TeammateHeroViewer` 在显示酒馆战棋的队友英雄伙伴（Battlegrounds Hero Buddy）时，通过 MODIFY_DEFINITION_COST 覆写 EntityDef 的 COST 值：

```csharp
actor.GetEntityDef().SetTag(GAME_TAG.COST, 
    actor.GetEntity().GetTag(GAME_TAG.MODIFY_DEFINITION_COST));
```

这确保 UI 显示的是伙伴的实际费用（可能随游戏进程动态变化），而非 dbf 中的静态定义费用。

### 值的来源

运行时由游戏逻辑设定。CARD_TAG 中无记录（0 条）。

### 生命周期

- 游戏进程中：根据条件（如酒馆等级）动态设定覆写费用
- UI 显示时：TeammateHeroViewer 使用此值替代 EntityDef.COST

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
MODIFY_DEFINITION_ATTACK = 473,
MODIFY_DEFINITION_HEALTH,    // = 474
MODIFY_DEFINITION_COST,      // = 475
```

### TeammateHeroViewer.cs — 酒馆战棋伙伴费用覆写
```csharp
if (actor.GetEntity().IsBattlegroundHeroBuddy() && actor.GetEntityDef() != null)
{
    actor.GetEntityDef().SetTag(GAME_TAG.COST, 
        actor.GetEntity().GetTag(GAME_TAG.MODIFY_DEFINITION_COST));
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MODIFY_DEFINITION_ATTACK | 473 | 修改定义攻击力——同系列 |
| MODIFY_DEFINITION_HEALTH | 474 | 修改定义生命值——同系列 |
| COST | 48 | 费用——MODIFY_DEFINITION_COST 覆写 COST 的定义值 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无覆写 |
| 1-10 | 覆写后的定义费用值 |

CARD_TAG 中无记录。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | MODIFY_DEFINITION_* 系列的其他消费者——除 TeammateHeroViewer 外是否还有更多使用点 | 仅找到一处 TeammateHeroViewer 引用 | MODIFY_DEFINITION_ATTACK (473) 和 HEALTH (474) 可能有更多消费者 |
