# LETTUCE_ROLE (1666)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag, SetTag], 12 files, 21 call sites
> `_query_dbf_tag.py` → 934 records (CARD_TAG.json) | `_query_card_tag.py` → 934 cards

## 机制

LETTUCE_ROLE 标记佣兵（Mercenary）的职业定位。值类型为 `TAG_ROLE` 枚举，定义四种角色：CASTER（1，斗士克制者）、FIGHTER（2，坦克克制者）、TANK（3，斗士克制者）、NEUTRAL（4，中立）。这个 tag 的值为 dbf 静态配置，写入方未在客户端代码中——客户端只读不写（唯一的 SetTag 在 UI 展示层，见下方 Hearthstone/UI/Card.cs）。

角色之间形成克制三角：CASTER 克 TANK，TANK 克 FIGHTER，FIGHTER 克 CASTER。这套克制关系在 `Entity.IsMyLettuceRoleStrongAgainst()` 中实现，影响对局中的伤害加成。

客户端对此 tag 的消费集中在两方面：（1）视觉呈现——根据角色选择进场法术、角色宝石、边框样式、背景图；（2）逻辑判定——对局中的克制计算、UI 数据模型填充。

### 值的来源

静态 dbf 配置，934 张卡牌在 `CARD_TAG.json` 中有此 tag。值分布：CASTER(1) 268 张，FIGHTER(2) 275 张，TANK(3) 277 张，NEUTRAL(4) 114 张。

### 生命周期

从卡牌定义（EntityDef）加载。客户端仅 UI 展示层有 SetTag 调用（Hearthstone/UI/Card.cs），逻辑层无写入——值的来源和可能的变化由服务端控制，客户端代码未暴露。Card.OnTagsChanged 中监听此 tag 以触发视觉刷新（与 LETTUCE_COOLDOWN_CONFIG/LETTUCE_CURRENT_COOLDOWN 共享同一条件分支）。客户端读取场景：进场法术选择、角色宝石渲染、对局中帧类型更新、克制判定、UI 数据模型构建。

## 代码引用

### Actor.cs — `GetMercenariesRole()`（行：4947-4958）

```csharp
private TAG_ROLE GetMercenariesRole()
{
    TAG_ROLE result = TAG_ROLE.INVALID;
    if (this.m_entity != null)
    {
        result = this.m_entity.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE);
    }
    else if (this.m_entityDef != null)
    {
        result = this.m_entityDef.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE);
    }
    return result;
}
```

读取佣兵角色，优先从运行时实体（m_entity）读取，其次从卡牌定义（m_entityDef）。用于设置角色宝石对象。

### Actor.cs — `UpdateLettuceMinionInPlayFrame()`（行：4962-4978）

```csharp
public void UpdateLettuceMinionInPlayFrame()
{
    if (this.m_lettuceMinionInPlayFrame == null)
    {
        return;
    }
    this.UpdateEliteComponent();
    TAG_ROLE role = TAG_ROLE.INVALID;
    if (this.m_entity != null)
    {
        role = this.m_entity.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE);
    }
    else if (this.m_entityDef != null)
    {
        role = this.m_entityDef.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE);
    }
    this.m_lettuceMinionInPlayFrame.UpdateFrameType(role);
}
```

更新佣兵在场上时的边框类型，根据角色使用不同的 frame 样式。

### Actor.cs — `DetermineSummonInSpell_HandToPlay()`（行：6125-6151）

```csharp
TAG_ROLE tag_ROLE;
if (this.m_entityDef != null)
{
    tag_CARDTYPE = this.m_entityDef.GetCardType();
    classType = this.m_entityDef.GetClass();
    tag_ROLE = (TAG_ROLE)this.m_entityDef.GetTag(GAME_TAG.LETTUCE_ROLE);
    // ...
}
else if (this.m_entity != null)
{
    // ...
    tag_ROLE = (TAG_ROLE)this.m_entity.GetTag(GAME_TAG.LETTUCE_ROLE);
    // ...
}
```

生成进场法术时获取角色信息，用于选择对应角色的进场特效。

### Card.cs — `GetDeterministicSpell()`（行：1948-1957）

```csharp
switch (this.m_entity.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE))
{
case TAG_ROLE.CASTER:
    return this.GetActorSpell(SpellType.LETTUCE_COME_IN_PLAY_CASTER, true);
case TAG_ROLE.FIGHTER:
    return this.GetActorSpell(SpellType.LETTUCE_COME_IN_PLAY_FIGHTER, true);
case TAG_ROLE.TANK:
    return this.GetActorSpell(SpellType.LETTUCE_COME_IN_PLAY_PROTECTOR, true);
default:
    standard = true;
```

根据角色选择进场法术：CASTER、FIGHTER、TANK 各自使用不同的 LETTUCE_COME_IN_PLAY 法术。

### Card.cs — `OnTagsChanged()`（行：2825-2827）

```csharp
if (tag == GAME_TAG.LETTUCE_ROLE || tag - GAME_TAG.LETTUCE_COOLDOWN_CONFIG <= 1)
{
    goto IL_6E;  // IL_6E: flag = true → 触发视觉刷新
}
```

在 tag 变化事件中，当 LETTUCE_ROLE 变动时标记需要刷新视觉（flag=true），走完整的 OnTagChanged 分支。

### Card.cs — `OnTagChanged()`（行：3124-3130）

```csharp
else if (tag != GAME_TAG.LETTUCE_ROLE)
{
    if (tag != GAME_TAG.LETTUCE_IS_COMBAT_ACTION_TAKEN && tag - GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY > 1)
    {
        goto IL_A24;
    }
    if (!this.CanShowActorVisuals())
    {
        return;
    }
```

当变化不是 LETTUCE_ROLE（而是其他佣兵相关 tag）时，更新佣兵技能顺序提示文字。

### CardDef.cs — `DetermineSummonInSpell_HandToPlay()`（行：182-191）

```csharp
switch (entity.GetTag(GAME_TAG.LETTUCE_ROLE))
{
case 1:
    return SpellType.LETTUCE_COME_IN_PLAY_CASTER;
case 2:
    return SpellType.LETTUCE_COME_IN_PLAY_FIGHTER;
case 3:
    return SpellType.LETTUCE_COME_IN_PLAY_PROTECTOR;
default:
{
    EntityDef entityDef = entity.GetEntityDef();
    if (entityDef == null)
    {
        Debug.Log(string.Format("CardDef.DetermineSummonInSpell_HandToPlay() - entityDef is null for entity {0}", entity));
        return SpellType.NONE;
    }
    int cost = entityDef.GetCost();
    TAG_PREMIUM premiumType = entity.GetPremiumType();
    // ... 后续通用进场逻辑
```

根据角色数值直接返回对应法术类型（代码中 TANK 被称为 PROTECTOR）。NEUTRAL(4) 和 INVALID(0) 落入 default 分支，走通用进场逻辑。注意此代码用裸数值（1/2/3）而非枚举名。

### CollectionManager.cs — 佣兵数据填充（行：6301）

```csharp
lettuceMercenary.m_role = entityDef.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE);
```

在构建收藏界面佣兵数据模型时读取角色，填充 `LettuceMercenary.m_role` 字段。

### Entity.cs — `IsMyLettuceRoleStrongAgainst()`（行：3695-3703）

```csharp
public bool IsMyLettuceRoleStrongAgainst(global::Entity otherEntity)
{
    if (otherEntity == null)
    {
        return false;
    }
    TAG_ROLE tag = base.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE);
    TAG_ROLE tag2 = otherEntity.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE);
    return (tag == TAG_ROLE.CASTER && tag2 == TAG_ROLE.TANK)
        || (tag == TAG_ROLE.TANK && tag2 == TAG_ROLE.FIGHTER)
        || (tag == TAG_ROLE.FIGHTER && tag2 == TAG_ROLE.CASTER);
}
```

克制判定核心逻辑：CASTER→TANK→FIGHTER→CASTER 循环克制。

### EntityBase.cs — `GetMercenaryRole()`（行：1252-1255）

```csharp
public TAG_ROLE GetMercenaryRole()
{
    return this.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE);
}
```

基础实体层提供的便捷访问方法。

### Hearthstone/UI/Card.cs — 角色边框判断（行：1082）

```csharp
if (entityDef4.IsMinion() && this.m_zone == TAG_ZONE.PLAY && entityDef4.HasTag(GAME_TAG.LETTUCE_ROLE))
{
    this.m_cardActor.m_lettuceMinionInPlayFrame.gameObject.SetActive(!this.m_actorGemObjectVisibility.HideMercenaryRoleBannerObject);
```

在场上（PLAY 区）且为随从时，根据是否有 LETTUCE_ROLE tag 决定是否显示佣兵角色横幅。

### Hearthstone/UI/Card.cs — 显示层 SetTag（行：1392）

```csharp
entityDef2.SetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE, this.m_displayedMercenaryRole);
```

**客户端代码中唯一的 SetTag 调用**。在 UI 展示卡牌时，将展示用的角色值写入克隆的 EntityDef。这是展示层数据设置，不是对局逻辑写入。

### LettuceFriendlyDisplay.cs — 佣兵队伍（行：979）

```csharp
lettuceMercenary.m_role = entityDef.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE);
```

在好友展示界面构建佣兵数据时读取角色。

### LettuceTutorialFourMissionEntity.cs — `GetCardByRole()`（行：232-242）

```csharp
private Card GetCardByRole(List<Card> cards, TAG_ROLE role)
{
    foreach (Card card in cards)
    {
        if (card.GetEntity().GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE) == role)
        {
            return card;
        }
    }
    return null;
}
```

教程关卡中按角色筛选卡牌。

### MercenariesAbilityTray.cs — `SetBackgroundForEntity()`（行：82-87）

```csharp
int tag = entity.GetTag(GAME_TAG.LETTUCE_ROLE);
this.HideAllBackgrounds();
GameObject backgroundForRole;
if (tag - 1 <= 2)
{
    backgroundForRole = this.GetBackgroundForRole((TAG_ROLE)tag, numberOfAbilities);
}
```

技能托盘根据佣兵角色选择对应背景图（tag-1 ≤ 2 即 CASTER/FIGHTER/TANK 三者之一）。NEUTRAL(4) 在此条件 `4-1=3 > 2` 不满足，落入 else 分支使用 INVALID 背景。

### MercenariesDeckCover.cs — `GetRoleCountInZone()`（行：33-61）

```csharp
switch (entity.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE))
{
case TAG_ROLE.CASTER:
    numCaster++;
    break;
case TAG_ROLE.FIGHTER:
    numFighter++;
    break;
case TAG_ROLE.TANK:
    numProtector++;
    break;
```

统计牌组中各角色的数量，用于佣兵牌组封面展示（各角色宝石上的数字）。NEUTRAL 角色不参与计数——switch 仅处理 CASTER/FIGHTER/TANK 三个 case，NEUTRAL(4) 落入隐式 default 被忽略。

### MercenaryFactory.cs — 数据模型（行：28）

```csharp
lettuceMercenaryDataModel.MercenaryRole = entityDef.GetTag<TAG_ROLE>(GAME_TAG.LETTUCE_ROLE);
```

工厂方法中创建佣兵数据模型时设置角色字段。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_COOLDOWN_CONFIG | 1669 | 同为佣兵能力系统 tag，在 Card.OnTagsChanged 中与 LETTUCE_ROLE 同一条件分支（`tag - LETTUCE_COOLDOWN_CONFIG <= 1`） |
| LETTUCE_IS_COMBAT_ACTION_TAKEN | 1668 | 在 Card.OnTagChanged 中与 LETTUCE_ROLE 相邻的条件分支 |
| LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY | 1697 | 在 Card.OnTagChanged 中与 LETTUCE_ROLE 相邻的条件分支 |
| LETTUCE_MERCENARY_EXPERIENCE | 1852 | 同在 Hearthstone/UI/Card.cs DisplayMercenaryCard 中设置，均为佣兵展示 tag |
| LETTUCE_PASSIVE_ABILITY | 1671 | 佣兵被动技能标记，被 Actor 在同一显示路径中检查 |

## 值语义

**类型**：枚举（TAG_ROLE）

| 值 | 枚举名 | 含义 |
|----|--------|------|
| 0 | INVALID | 无效/未设置 |
| 1 | CASTER | 斗士 —— 克制 TANK，被 FIGHTER 克制 |
| 2 | FIGHTER | 斗士 —— 克制 CASTER，被 TANK 克制 |
| 3 | TANK | 坦克 —— 克制 FIGHTER（代码中有时称为 PROTECTOR），被 CASTER 克制 |
| 4 | NEUTRAL | 中立 —— 不参与克制关系 |

**dbf**：CARD_TAG.json 934 条记录。值 1/2/3 分布均匀（~270 张），值 4（NEUTRAL）较少（114 张）。值由 dbf 静态配置，对局中不变。
