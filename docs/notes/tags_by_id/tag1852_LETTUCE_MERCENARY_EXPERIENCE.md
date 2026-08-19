# LETTUCE_MERCENARY_EXPERIENCE (1852)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag, SetTag], 3 files, 5 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

存储佣兵战纪（Mercenaries）中一名佣兵的经验值。值为经验值总量，客户端通过 `GameUtils.GetMercenaryLevelFromExperience()` 将其转换为佣兵等级后显示在 UI 上。

客户端有两类消费者：
1. **UI 显示**：Actor.cs 读取此 tag 将经验值转换为等级文字，显示在佣兵卡牌头像上。
2. **战斗特效选择**：LettuceMissionEntity.cs 在佣兵攻击时读取此 tag 计算等级——若等级超过 20，使用特殊的高等级攻击法术特效 prefab。

与其他 tag 不同的是，客户端代码中同时有 **SetTag** 写入：Hearthstone/UI/Card.cs 在构造佣兵卡牌展示对象时直接通过 SetTag 写入经验值。这是客户端对展示用实体定义（EntityDef）的本地修改，用于 UI 渲染——不影响服务端维护的真实经验值。

### 值的来源

dbf 无记录——运行时佣兵状态 tag。服务端维护真实经验值，客户端 Actor/Entity 层读取展示。Hearthstone/UI/Card.cs 中另有本地 SetTag 写入到展示用的 EntityDef 对象上，这是 UI 层的数据注入，用于在不需要真实服务端连接时也能显示经验值。

### 生命周期

佣兵经验值随战斗提升，由服务端维护。客户端在对局和收藏界面中读取显示。UI 层的本地 SetTag 写入发生在卡牌展示对象初始化时。

## 代码引用

### 读取侧

#### Actor.cs — 佣兵等级显示（EntityDef 路径，行：3040-3041）

```csharp
int tag = entityDef.GetTag(GAME_TAG.LETTUCE_MERCENARY_EXPERIENCE);
this.m_mercenaryLevelObject.SetLevelText(GameUtils.GetMercenaryLevelFromExperience(tag));
```

从 EntityDef 读取经验值，转换为等级后设置到佣兵等级 UI 组件上。此路径通常用于静态展示（如收藏界面、预构造的佣兵卡牌）。

#### Actor.cs — 佣兵等级显示（Entity 路径，行：3790-3791）

```csharp
int tag = entity.GetTag(GAME_TAG.LETTUCE_MERCENARY_EXPERIENCE);
this.m_mercenaryLevelObject.SetLevelText(GameUtils.GetMercenaryLevelFromExperience(tag));
```

同样的逻辑，但从对局中的 Entity 对象读取——用于战斗中显示佣兵当前等级。

#### LettuceMissionEntity.cs — 高等级攻击特效（行：1305-1308）

```csharp
int mercenaryLevelFromExperience = GameUtils.GetMercenaryLevelFromExperience(attacker.GetTag(GAME_TAG.LETTUCE_MERCENARY_EXPERIENCE));
if (mercenaryLevelFromExperience > 20)
{
    return "AttackSpellController_Mercenaries_HighLevel.prefab:a1d93a294c041f740ba2ea9e2756a3ce";
}
```

在佣兵攻击时，根据经验值计算等级。若超过 20 级，使用特殊的高等级攻击 spell controller prefab，产生不同的攻击动画效果。

### 写入侧

#### Hearthstone/UI/Card.cs — SetMercenaryExperience property setter（行：753-762）

```csharp
this.m_mercenaryExperienceInitial = value;
Actor cardActor = this.m_cardActor;
if (cardActor != null)
{
    EntityDef entityDef = cardActor.GetEntityDef();
    if (entityDef != null)
    {
        entityDef.SetTag(GAME_TAG.LETTUCE_MERCENARY_EXPERIENCE, value);
    }
}
```

UI Card 对象的属性 setter：设置经验值后，立即同步到关联 Actor 的 EntityDef 上。这是客户端 UI 层的本地数据注入。

#### Hearthstone/UI/Card.cs — 卡牌展示初始化（行：1394）

```csharp
entityDef2.SetTag(GAME_TAG.LETTUCE_MERCENARY_EXPERIENCE, this.m_mercenaryExperienceInitial);
```

在卡牌展示对象初始化时，将缓存的初始经验值写入新构造的 EntityDef。确保展示对象在创建时就有正确的经验值数据。

### GAME_TAG.cs — 枚举定义（行：2065）

```csharp
LETTUCE_MERCENARY_EXPERIENCE = 1852,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_ROLE | — | 同代码块（Hearthstone/UI/Card.cs:1392）：在相同初始化流程中设置，表示佣兵职业角色 |
| LETTUCE_MERCENARY | — | 前置条件：IsLettuceMercenary() 检查通过后才读取经验值（LettuceMissionEntity.cs:1301） |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 佣兵无经验——等级为最低 |
| N（N > 0） | 经验值总量，通过 GetMercenaryLevelFromExperience() 转换为佣兵等级。N > 20 级对应的经验值阈值将触发高等级攻击特效 |
