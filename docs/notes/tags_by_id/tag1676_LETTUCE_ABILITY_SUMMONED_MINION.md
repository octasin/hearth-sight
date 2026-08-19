# LETTUCE_ABILITY_SUMMONED_MINION (1676)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 4 files, 6 call sites
> `_query_dbf_tag.py` → 128 records (CARD_TAG.json) | `_query_card_tag.py` → 128 cards
> 🔵 客户端可验证（GetTag, HasTag）

## 机制

此 tag 用于佣兵战棋（Lettuce/Mercenaries）模式，标记一个佣兵**技能**（ability）实体是否为"召唤随从"类型（而非施法类型）。其值为一个整数，存储该技能所召唤随从的 **Card DB ID**，用于在 UI 中预览召唤物。

在游戏中，佣兵技能分为三类（通过 tag 组合区分）：
- **施法型**（spell casting）：`IsLettuceAbility() && !HasTag(LETTUCE_ABILITY_SUMMONED_MINION)` — 无此 tag 且不是装备
- **召唤型**（minion summoning）：`IsLettuceAbility() && HasTag(LETTUCE_ABILITY_SUMMONED_MINION)` — 有此 tag
- **装备型**（equipment）：`IsLettuceAbility() && HasTag(LETTUCE_IS_EQUPIMENT)` — 有 LETTUCE_IS_EQUPIMENT tag

召唤型与装备型/施法型是互斥关系：一个有 LETTUCE_ABILITY_SUMMONED_MINION tag 的技能不会同时是装备型或施法型。

当技能实体有此 tag 时，其值被读取为 Card DB ID，用于：
- 通过 `GetSummonedMinionEntityDef()` 获取所召唤随从的 EntityDef
- 在卡牌 UI 上显示召唤预览特效（`LETTUCE_ABILITY_SUMMON_PREVIEW`），包含随从的攻防数据和缩放比例
- 在佣兵详情界面的技能升级预览中判断该技能是否为召唤型

值的来源：此 tag 的值在 dbf 的 CARD_TAG 中静态配置（128 条记录），推测由服务端在实体初始化时下发（客户端代码中未见网络消息接收或实体初始化中设置此 tag 的逻辑）。客户端只读取，不写入。

## 代码引用

### Card.cs — `DetermineInitialSpellState()`（行：513）

```csharp
if (GameState.Get().IsValidOption(this.m_entity, null))
{
    int tag = this.m_entity.GetTag(GAME_TAG.LETTUCE_ABILITY_SUMMONED_MINION);
    if (tag > 0)
    {
        Spell spell = this.m_actor.GetSpell(SpellType.LETTUCE_ABILITY_SUMMON_PREVIEW);
        if (spell != null)
        {
            int value = lettuceAbilitiesSourceEntity.GetZonePosition() + 1;
            PlayMakerFSM component5 = spell.gameObject.GetComponent<PlayMakerFSM>();
            component5.FsmVariables.GetFsmInt("FakeMinionZonePosition").Value = value;
            component5.FsmVariables.GetFsmInt("FakeMinionDbId").Value = tag;
            component5.FsmVariables.GetFsmInt("FakeMinionAttack").Value = this.m_entity.GetATK();
            component5.FsmVariables.GetFsmInt("FakeMinionHealth").Value = this.m_entity.GetHealth();
            // ... scale ...
            spell.ActivateState(SpellStateType.BIRTH);
        }
    }
}
```

当召唤型技能在有效选项中时，读取 tag 值作为召唤预览所需的数据：召唤物 DB ID、攻击力、生命值，驱动 `LETTUCE_ABILITY_SUMMON_PREVIEW` 法术特效。

### Card.cs — `DeactivateSpell()`（行：626）

```csharp
if (this.m_entity.IsLettuceAbility() && this.m_entity.HasTag(GAME_TAG.LETTUCE_ABILITY_SUMMONED_MINION))
{
    this.m_actor.ActivateSpellDeathState(SpellType.LETTUCE_ABILITY_SUMMON_PREVIEW);
}
```

卡牌取消激活时，如果有此 tag，则播放召唤预览特效的死亡动画。

### EntityBase.cs — `IsLettuceAbilitySpellCasting()`（行：388）

```csharp
public bool IsLettuceAbilitySpellCasting()
{
    return this.IsLettuceAbility() && !this.HasTag(GAME_TAG.LETTUCE_ABILITY_SUMMONED_MINION);
}
```

施法型技能 = 是佣兵技能且**没有**此 tag。

### EntityBase.cs — `IsLettuceAbilityMinionSummoning()`（行：394）

```csharp
public bool IsLettuceAbilityMinionSummoning()
{
    return this.IsLettuceAbility() && this.HasTag(GAME_TAG.LETTUCE_ABILITY_SUMMONED_MINION);
}
```

召唤型技能 = 是佣兵技能且**有**此 tag。

### EntityDef.cs — `GetSummonedMinionEntityDef()`（行：81）

```csharp
public EntityDef GetSummonedMinionEntityDef()
{
    int tag = base.GetTag(GAME_TAG.LETTUCE_ABILITY_SUMMONED_MINION);
    if (this.m_cachedLettuceAbilitySummonedMinion.CardDBId != tag)
    {
        this.m_cachedLettuceAbilitySummonedMinion.CardDBId = tag;
        this.m_cachedLettuceAbilitySummonedMinion.CardId = GameUtils.TranslateDbIdToCardId(this.m_cachedLettuceAbilitySummonedMinion.CardDBId, false);
    }
    return DefLoader.Get().GetEntityDef(this.m_cachedLettuceAbilitySummonedMinion.CardId);
}
```

读取 tag 值作为 Card DB ID，通过 `TranslateDbIdToCardId` 转换为 Card ID，再从 DefLoader 获取完整的 EntityDef。有缓存机制，只在 DB ID 变化时重新查询。

### MercenaryDetailDisplay.cs — `OnAbilityClicked()`（行：735）

```csharp
EntityDef entityDef = DefLoader.Get().GetEntityDef(abilityTierCard.CardId);
lettuceAbilityUpgradeDisplayDataModel.IsMinion = entityDef.HasTag(GAME_TAG.LETTUCE_ABILITY_SUMMONED_MINION);
CollectionUtils.PopulateCardNameData(entityDef, abilityTierCard);
```

佣兵详情界面中，技能升级预览时通过此 tag 判断该技能是否为召唤型，用于 UI 展示区分。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_IS_EQUPIMENT | 1677 | 同为佣兵技能分类 tag，`IsLettuceEquipment()` = `IsLettuceAbility() && HasTag(LETTUCE_IS_EQUPIMENT)`。召唤型、施法型、装备型三者通过此 tag 和 LETTUCE_ABILITY_SUMMONED_MINION 的组合互斥区分 |
| LETTUCE_MERCENARY | 1723 | 佣兵实体标记，`IsLettuceAbility()` 的内部实现依赖此 tag 区分佣兵实体与普通实体 |

## 值语义

**类型**：引用（Card DB ID）

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 技能为施法型（非召唤型） |
| > 0 | 技能为召唤型，值为所召唤随从的 Card DB ID |

dbf 中此 tag 的值分布为每卡唯一的 Card DB ID（128 条记录，128 个不同值），每条对应一张可召唤的佣兵随从卡。
