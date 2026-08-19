# CARDTYPE (202)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 13 files, 24 call sites
> `_query_dbf_tag.py` → 35228 records | `_query_card_tag.py` → 35037 cards

## 机制

CARDTYPE 是卡牌的类型标记，值为 `TAG_CARDTYPE` 枚举。决定卡牌的基础类型（随从、法术、武器、英雄等），是客户端中最频繁使用的属性之一——驱动了 IsHero、IsSpell、IsMinion 等类型判断方法，控制 Actor 选择、视觉效果、卡牌名称更新等核心逻辑。

EntityBase 提供了 8 个 `Is*()` 便捷方法，每个都直接读取 CARDTYPE 做等值比较：`IsHero()`(=3), `IsHeroPower()`(=10), `IsGameModeButton()`(=12), `IsLettuceAbility()`(=23), `IsMinion()`(=4), `IsSpell()`(=5), `IsWeapon()`(=7), `IsLocation()`(=39)。这些方法被广泛用于游戏逻辑分流。

Entity 类在两个入口监听 CARDTYPE 的变化：(1) `OnTagChanged` 中，当 tag 变化为 CARDTYPE 时调用 `SetRealTimeCardType` 更新运行时类型；(2) `OnFullEntity` 中同样检查 CARDTYPE 并调用 `SetRealTimeCardType`。`ShouldUpdateActorOnChangeEntity` 也将 CARDTYPE 列为需要更新 Actor 的 tag 之一——类型变化意味着卡牌外观需要重建。

CARDTYPE 在 `IsNameChange` 中被视为名称相关的 tag（与 ZONE、ENTITY_ID 同级）——类型变化会触发卡牌名称重新计算，因为不同类型的卡牌（如英雄 vs 随从）名称显示规则不同。

### 值的来源

值由 dbf 静态配置（35037 条 CARD_TAG 记录）。运行时 `SetTag` 出现在三个场景：(1) `CutsceneCardLoader` 创建过场动画实体时设置；(2) `TeammateGameModeButtonViewer` 将队友游戏模式按钮实体类型设为 GAME_MODE_BUTTON；(3) `TeammateViewer` 设置队友卡牌的实际类型。这些 SetTag 用于创建预览/动画实体，非对局中的真实卡牌。

正常对局中 CARDTYPE 由 dbf 静态决定，对局中一般不变。PowerTaskList 中对 CARDTYPE == 6（ENCHANTMENT）有特殊标记处理，**推测**与附魔的动态创建/移除有关，但具体创建代码路径未在客户端代码中展示。

### 生命周期

卡牌创建时从 dbf 读取初始值（静态）。正常对局中 CARDTYPE 一般不变——卡牌的类型是固有属性。Enchantment（值 6）可能在对局中被动态创建（通过 PowerTaskList 中对该类型的特殊处理可见）。`ShouldUpdateActorOnChangeEntity` 显示 CARDTYPE 被监控变化——说明在某些场景下类型确实会改变（如单一卡牌在不同阶段表现为不同类型）。

## 代码引用

### 消费代码——类型判断（EntityBase.cs）

**IsHero()** — 行：358
```csharp
public bool IsHero()
{
    return this.GetTag(GAME_TAG.CARDTYPE) == 3;
}
```

**IsSpell()** — 行：442
```csharp
public bool IsSpell()
{
    return this.GetTag(GAME_TAG.CARDTYPE) == 5;
}
```

**IsMinion()** — 行：406
```csharp
public bool IsMinion()
{
    return this.GetTag(GAME_TAG.CARDTYPE) == 4;
}
```

**IsWeapon()** — 行：448
```csharp
public bool IsWeapon()
{
    return this.GetTag(GAME_TAG.CARDTYPE) == 7;
}
```

**IsHeroPower()** — 行：364
```csharp
public bool IsHeroPower()
{
    return this.GetTag(GAME_TAG.CARDTYPE) == 10;
}
```

**IsLocation()** — 行：454
```csharp
public bool IsLocation()
{
    return this.GetTag(GAME_TAG.CARDTYPE) == 39;
}
```

**IsGameModeButton()** — 行：370
```csharp
public bool IsGameModeButton()
{
    return this.GetTag(GAME_TAG.CARDTYPE) == 12;
}
```

**IsLettuceAbility()** — 行：376
```csharp
public bool IsLettuceAbility()
{
    return this.GetTag(GAME_TAG.CARDTYPE) == 23;
}
```

8 个方法展示了 CARDTYPE 作为类型分派的核心角色——直接等值比较驱动后续逻辑。

### 消费代码——变化响应（Entity.cs）

**ShouldUpdateActorOnChangeEntity()** — 行：113
```csharp
private bool ShouldUpdateActorOnChangeEntity(Network.HistChangeEntity changeEntity)
{
    return this.IsTagChanged(changeEntity, GAME_TAG.CARDTYPE) || base.GetTag(GAME_TAG.CARDTYPE) != (int)this.m_realTimeCardType || this.IsTagChanged(changeEntity, GAME_TAG.PREMIUM) || ...;
}
```

CARDTYPE 变化时需更新 Actor——类型改变意味着卡牌外观（边框、板式、动画）需要重建。

**OnTagChanged 处理** — 行：182
```csharp
if (tag == GAME_TAG.CARDTYPE)
{
    this.SetRealTimeCardType((TAG_CARDTYPE)change.Value);
    return;
}
```

CARDTYPE 变化时立即更新 `m_realTimeCardType`——这是运行时卡牌类型的缓存。

**OnFullEntity 同逻辑** — 行：2869
```csharp
if (name == GAME_TAG.CARDTYPE)
{
    this.SetRealTimeCardType((TAG_CARDTYPE)tag.Value);
    continue;
}
```

完整实体加载时同样设置实时类型。

**IsNameChange()** — 行：1403-1405
```csharp
if (tag <= GAME_TAG.CARDTYPE)
{
    if (tag - GAME_TAG.ZONE > 1 && tag != GAME_TAG.ENTITY_ID && tag != GAME_TAG.CARDTYPE)
    {
        return false;
    }
}
```

CARDTYPE 被视为"名称相关"——类型变化会触发卡牌名称重新计算。

### 写入代码——运行时 SetTag

**CutsceneCardLoader.cs** — 行：293
```csharp
entity.SetTag<TAG_CARDTYPE>(GAME_TAG.CARDTYPE, type);
entity.SetTag<TAG_CARDTYPE>(GAME_TAG.CUTSCENE_CARD_TYPE, type);
```

过场动画中创建实体时设置类型。

**TeammateGameModeButtonViewer.cs** — 行：324
```csharp
entity.SetTag<TAG_CARDTYPE>(GAME_TAG.CARDTYPE, TAG_CARDTYPE.GAME_MODE_BUTTON);
```

队友模式下设置游戏模式按钮类型。

**TeammateViewer.cs** — 行：371
```csharp
entity.SetTag(GAME_TAG.CARDTYPE, entityData.Type);
```

队友卡牌查看器中根据数据设置类型。

### 关联代码——其他使用场景

**BigCard.cs** — 行：386
```csharp
if (entityDef.GetTag(GAME_TAG.CARDTYPE) != 10)
{
    return ActorNames.GetHandActor(entityDef, (TAG_PREMIUM)entityDef.GetTag(GAME_TAG.PREMIUM));
}
```

英雄技能卡牌（CARDTYPE != 10）不适用标准手牌 Actor 选择逻辑。

**RewardBoxesDisplay.cs** — 行：455
```csharp
bool flag = GameUtils.GetCardTagValue(cardRewardData.CardID, GAME_TAG.CARDTYPE) == 3;
if (component.m_cardRewardGlow != null)
{
    component.m_cardRewardGlow.SetActive(!flag);
}
```

英雄卡（CARDTYPE == 3）在奖励框中不显示发光效果。

**RewardUtils.cs** — 行：3187
```csharp
return GameDbf.GetIndex().GetCardTagValue(cardId, GAME_TAG.CARDTYPE) == 3 && GameUtils.GetCardHeroRecordForCardId(cardId) != null;
```

英雄皮肤判断：CARDTYPE == 3（HERO）且存在对应的英雄记录。

**PowerTaskList.cs** — 行：1465
```csharp
if (name == GAME_TAG.CARDTYPE && tag2.Value == 6)
{
    flag8 = true;
    break;
}
```

附魔类型（CARDTYPE == 6）触发 PowerTaskList 中的特殊标记——推测附魔的创建/移除需要在 Power 处理中特殊处理。

**InputManager.cs** — 行：2737
```csharp
TelemetryManager.Client().SendDragDropCancelPlayCard((long)GameMgr.Get().GetMissionId(), ((TAG_CARDTYPE)cancelledEntity.GetTag(GAME_TAG.CARDTYPE)).ToString());
```

取消拖放时，CARDTYPE 被发送到遥测——用于分析玩家行为时区分卡牌类型。

**CutsceneTimeline.cs** — 行：296
```csharp
cardType = (TAG_CARDTYPE)entity.GetTag(GAME_TAG.CARDTYPE);
```

过场动画时间线中读取 CARDTYPE 以确定播放动作类型。

**Tags.cs** — 行：52
```csharp
case GAME_TAG.CARDTYPE:
    goto IL_116;
```

switch 中跳转到 IL_116 进行专门处理。具体逻辑在 IL 级别。

**GameDbfIndex.cs** — 行：1025
```csharp
dictionary.Add(GAME_TAG.CARDTYPE, 4);
```

硬编码示例卡牌中 CARDTYPE 设为 4（MINION）。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 35037 | 几乎所有卡牌都有 CARDTYPE 配置 |
| SUBSET_RULE | 191 | 类型过滤子集规则 |

CARD_TAG 中 CARDTYPE 值对应 `TAG_CARDTYPE` 枚举。统计通过 `_query_card_tag.py 202 --all` 获取。

## 值语义

**类型**：枚举（TAG_CARDTYPE）

| 值 | TAG_CARDTYPE | 来源 | 客户端消费证据 |
|----|-------------|------|---------------|
| 0 | INVALID | TAG_CARDTYPE.cs | 默认值 |
| 1 | GAME | TAG_CARDTYPE.cs | — |
| 2 | PLAYER | TAG_CARDTYPE.cs | — |
| 3 | HERO | TAG_CARDTYPE.cs | EntityBase.IsHero + RewardBoxesDisplay + RewardUtils |
| 4 | MINION | TAG_CARDTYPE.cs | EntityBase.IsMinion |
| 5 | SPELL | TAG_CARDTYPE.cs | EntityBase.IsSpell |
| 6 | ENCHANTMENT | TAG_CARDTYPE.cs | PowerTaskList 特殊标记 |
| 7 | WEAPON | TAG_CARDTYPE.cs | EntityBase.IsWeapon |
| 8 | ITEM | TAG_CARDTYPE.cs | — |
| 9 | TOKEN | TAG_CARDTYPE.cs | — |
| 10 | HERO_POWER | TAG_CARDTYPE.cs | EntityBase.IsHeroPower + BigCard 排除逻辑 |
| 11 | BLANK | TAG_CARDTYPE.cs | — |
| 12 | GAME_MODE_BUTTON | TAG_CARDTYPE.cs | EntityBase.IsGameModeButton + TeammateGameModeButtonViewer SetTag |
| 22 | MOVE_MINION_HOVER_TARGET | TAG_CARDTYPE.cs | — |
| 23 | LETTUCE_ABILITY | TAG_CARDTYPE.cs | EntityBase.IsLettuceAbility |
| 24 | LETTUCE_EQUIPMENT (推测) | TAG_CARDTYPE.cs 隐式递增 | — |
| 25 | BATTLEGROUND_HERO_BUDDY | TAG_CARDTYPE.cs 隐式递增 | — |
| 39 | LOCATION | TAG_CARDTYPE.cs | EntityBase.IsLocation |
| 40 | BATTLEGROUND_QUEST_REWARD | TAG_CARDTYPE.cs 隐式递增 | — |
| 42 | BATTLEGROUND_SPELL | TAG_CARDTYPE.cs | — |
| 43 | BATTLEGROUND_ANOMALY | TAG_CARDTYPE.cs | — |
| 44 | BATTLEGROUND_TRINKET | TAG_CARDTYPE.cs | — |
| 45 | PET | TAG_CARDTYPE.cs | — |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PREMIUM | 12 | ShouldUpdateActorOnChangeEntity 中与 CARDTYPE 并列——CARDTYPE 变化 + PREMIUM 变化都可能触发 Actor 更新 |
| CUTSCENE_CARD_TYPE | — | CutsceneCardLoader 中同时设置，过场动画中的辅助类型标记 |
| ZONE | — | IsNameChange 中 CARDTYPE 与 ZONE 同级（名称相关 tag）；CutsceneCardLoader 中同时设置 |
| ENTITY_ID | — | IsNameChange 中与 CARDTYPE 同级 |
| CLASS | 199 | GameDbfIndex 中并列配置；同为卡牌基础属性 |
| CARDRACE | 200 | GameDbfIndex 中并列配置；同为卡牌基础属性 |
| RARITY | 203 | GameDbfIndex 中并列配置；同为卡牌基础属性 |
| CARD_SET | 183 | GameDbfIndex 中并列配置 |
| IMMUNE | — | Entity.cs OnTagChanged 中与 CARDTYPE 在同一分支结构（相邻 tag 比较链） |
| LETTUCE_MERCENARY | — | ShouldUpdateActorOnChangeEntity 中与 CARDTYPE 并列检查 |
