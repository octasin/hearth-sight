# LETTUCE_PASSIVE_ABILITY (1671)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 438 records (CARD_TAG.json) | `_query_card_tag.py` → 438 cards

## 机制

LETTUCE_PASSIVE_ABILITY 标记一张佣兵技能卡牌为被动技能。从名称推断，被动技能不需要玩家主动选择使用——它持续生效（具体游戏效果由服务端/power 脚本控制，客户端代码未暴露），因此没有速度值（speed wing 隐藏）。推测被动技能不受冷却机制约束（被动技能不应有冷却配置，与 LETTUCE_COOLDOWN_CONFIG(1669) 互斥，但客户端代码中未展示直接互斥逻辑）。

客户端代码中的唯一消费在 `LettuceAbilityActor.AbilityIsPassiveOrStartOfGame()`：判断技能是否为被动或开场技能，进而控制速度翼（speed wing）的显示。速度翼是技能卡牌上显示速度数值（COST）的 UI 组件（LettuceAbilityActor 中 m_speedWing 与 m_costTextMesh 在同一显示更新路径）。被动技能和开场技能都不显示速度翼，从名称推断因为无需手动选择使用速度。

此 tag 由 dbf 静态配置（从名称推断）。写入方未在客户端代码中。438 张卡牌在 CARD_TAG.json 中有此 tag，值均为 1（布尔真）。

### 值的来源

dbf 静态配置。438 张卡牌在 `CARD_TAG.json` 中有此 tag，值全部为 1。

### 生命周期

对局开始时从卡牌定义加载，对局过程中不变。客户端仅在技能 Actor 更新显示时读取以隐藏速度翼。

## 代码引用

### LettuceAbilityActor.cs — `AbilityIsPassiveOrStartOfGame()`（行：91-93）

```csharp
private bool AbilityIsPassiveOrStartOfGame()
{
    return (this.m_entityDef != null
        && (this.m_entityDef.HasTag(GAME_TAG.LETTUCE_PASSIVE_ABILITY)
         || this.m_entityDef.HasTag(GAME_TAG.LETTUCE_START_OF_GAME_ABILITY)))
        || (this.m_entity != null
        && (this.m_entity.HasTag(GAME_TAG.LETTUCE_PASSIVE_ABILITY)
         || this.m_entity.HasTag(GAME_TAG.LETTUCE_START_OF_GAME_ABILITY)));
}
```

判断技能是否为被动或开场技能。优先从 EntityDef 检查，其次从运行时 Entity。两个 tag 任一命中即返回 true。

**调用位置**：`UpdateSpeedWingState()`（行：83-86）：

```csharp
if (this.AbilityIsPassiveOrStartOfGame())
{
    active = false;
}
```

当技能为被动或开场技能时，隐藏速度翼（speed wing）。冷却中的技能也会隐藏速度翼（同方法中前一个判断）。

### GAME_TAG.cs — 枚举定义（行：2081）

```csharp
LETTUCE_PASSIVE_ABILITY = 1671,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_START_OF_GAME_ABILITY | - | 同在 AbilityIsPassiveOrStartOfGame() 中检查。开场技能也隐藏速度翼，与被动技能共享同一显示逻辑 |
| LETTUCE_CURRENT_COOLDOWN | 1670 | 同在 UpdateSpeedWingState() 中，冷却中的技能也隐藏速度翼。被动技能与冷却互斥——被动技能不会进入冷却 |
| LETTUCE_COOLDOWN_CONFIG | 1669 | 同为佣兵技能系统 tag。被动技能不应有冷却配置 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非被动技能（正常技能，需手动选择使用） |
| 1 | 被动技能（持续生效，无速度翼，无冷却） |

**dbf**：CARD_TAG.json 438 条记录，值全部为 1。意味着 438 张拥有此 tag 的卡牌均为被动技能。值 0 的卡牌不设此 tag（而非设 0），这是 dbf 稀疏存储的常规模式。
