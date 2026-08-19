# REBORN (1085)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag, GetTag], 6 files, 6 call sites
> `_query_dbf_tag.py` → 168 records (CARD_TAG 166 + KEYWORD_TEXT 1 + SUBSET_RULE 1) | `_query_card_tag.py` → 166 cards
> 🔵 客户端可验证（HasTag/GetTag 存在）

## 机制

REBORN（复生）是炉石的关键词能力：具有复生的随从在第一次被消灭后，会以 1 点生命值复活。复生效果每张卡牌仅触发一次——复活后的随从不再具有复生能力。服务端在随从被消灭时检查此 tag 并处理复生逻辑（客户端代码中写入方未暴露）。

### 值的来源

主要来自 dbf 静态配置（CARD_TAG 中 166 张卡牌，全部 value=1）。其中 109 条为 isPowerKeywordTag（卡牌自身关键词），56 条为 isReferenceTag（通过关联引用获得）。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_REBORN`。SUBSET_RULE 中有一条规则使用此 tag 作为卡牌子集筛选条件。运行时也可通过效果/aura 动态赋予或移除。

### 生命周期

卡牌设计时在 dbf CARD_TAG 中静态配置。对局开始时加载到实体 tag 表。随从首次被消灭时，服务端检查此 tag 决定是否触发复生，触发后将随从以 1 血复活并移除此 tag。客户端在以下时机读取：随从视觉状态检查（Actor.cs）、死亡动画选择（Card.cs）、实体属性查询（EntityBase.cs HasReborn）、游戏回放 tag 跟踪（RewindGameSpellController）、战场关键词提示（TooltipPanelManager）、战场齐利亚斯文本构建（BattlegroundsZilliaxCardTextBuilder）。

## 代码引用

### Actor.cs — `IsEntityStateBadForDiamondVisuals()`（行：1622）

```csharp
bool flag = this.m_entity.HasTag(GAME_TAG.FROZEN);
bool flag2 = this.m_entity.HasTag(GAME_TAG.REBORN);
bool flag3 = this.m_entity.HasTag(GAME_TAG.STEALTH);
bool flag4 = this.m_entity.HasTag(GAME_TAG.DORMANT);
bool flag5 = this.m_entity.HasTag(GAME_TAG.ENRAGED);
bool flag6 = this.m_entity.HasTag(GAME_TAG.IS_VAMPIRE);
global::Card card = this.GetCard();
if (card != null)
{
    Spell actorSpell = card.GetActorSpell(SpellType.DORMANT, false);
    if (actorSpell != null && actorSpell.GetActiveState() != SpellStateType.NONE)
    {
        flag4 = true;
    }
}
bool flag7 = false;
if (this.m_card != null && this.m_card.GetZone() is ZoneGraveyard)
{
    flag7 = true;
}
return flag || flag2 || flag3 || flag4 || flag5 || flag7 || flag6;
```

检查实体是否处于不适合显示钻石卡视觉特效的状态。REBORN 与 FROZEN、STEALTH、DORMANT、ENRAGED、IS_VAMPIRE 并列——任何一项为真则跳过钻石卡特效。

### BattlegroundsZilliaxCardTextBuilder.cs — `m_zilliaxMinionDBIDToKeywords` 字典（行：121）

```csharp
private readonly Dictionary<int, GAME_TAG> m_zilliaxMinionDBIDToKeywords = new Dictionary<int, GAME_TAG>
{
    {
        107909,
        GAME_TAG.TAUNT
    },
    {
        107910,
        GAME_TAG.REBORN
    },
    {
        107911,
        GAME_TAG.DIVINE_SHIELD
    },
    {
        108931,
        GAME_TAG.STEALTH
    },
    {
        109802,
        GAME_TAG.WINDFURY
    },
    {
        109811,
        GAME_TAG.MAGNETIC
    }
};
```

战场齐利亚斯模块化随从的关键词映射。DBID 107910 的模块对应 REBORN 关键词，用于拼接卡牌描述文本。

### Card.cs — `HandlePlayActorDeath()`（行：10249）

```csharp
if (!this.m_cardDef.CardDef.m_SuppressDeathrattleDeath && this.m_entity.HasDeathrattle() && !this.m_entity.IsDeathrattleDisabled())
{
    this.ActivateActorSpell(oldActor, SpellType.DEATHRATTLE_DEATH);
}
if (!this.m_cardDef.CardDef.m_SuppressDeathrattleDeath && this.m_entity.HasTag(GAME_TAG.REBORN))
{
    this.ActivateActorSpell(oldActor, SpellType.REBORN_DEATH);
}
```

随从死亡动画处理。在检查亡语死亡动画后，单独检查 REBORN tag：如果为真且死亡特效未被抑制，则播放 REBORN_DEATH 法术特效（复生触发的特殊死亡动画），而非普通死亡动画。

### EntityBase.cs — `HasReborn()`（行：931）

```csharp
public bool HasReborn()
{
    return this.GetTag(GAME_TAG.REBORN) > 0;
}
```

实体属性便捷查询方法。用 GetTag 读取 REBORN 值，> 0 则为真。这是布尔关键词 tag 的标准查询模式。

### RewindGameSpellController.cs — `GetPriorityTagsList()`（行：198）

```csharp
List<GAME_TAG> list = new List<GAME_TAG>
{
    GAME_TAG.ZONE,
    GAME_TAG.ZONE_POSITION,
    GAME_TAG.DAMAGE,
    GAME_TAG.HEALTH,
    GAME_TAG.ATK,
    GAME_TAG.SILENCED,
    GAME_TAG.IMMUNE,
    GAME_TAG.DIVINE_SHIELD,
    GAME_TAG.TAUNT,
    GAME_TAG.REBORN,
    GAME_TAG.DEATHRATTLE,
    GAME_TAG.LIFESTEAL,
    GAME_TAG.TRIGGER_VISUAL,
    GAME_TAG.POISONOUS,
    GAME_TAG.BATTLECRY,
    GAME_TAG.SPELLPOWER,
    GAME_TAG.RUSH,
    GAME_TAG.WINDFURY,
    GAME_TAG.ELUSIVE,
    GAME_TAG.CANT_BE_TARGETED_BY_HERO_POWERS,
    GAME_TAG.ELITE,
    GAME_TAG.STEALTH,
    ...
};
```

REBORN 被列入游戏回放（Rewind）系统的优先 tag 跟踪列表。回放系统需要追踪这些 tag 的变化以正确重放游戏状态。

### TooltipPanelManager.cs — 战场关键词提示（行：1962）

```csharp
if (tag == GAME_TAG.REBORN)
{
    this.SetupKeywordPanel(GAME_TAG.BACON_REBORN_TOOLTIP);
    return true;
}
```

在战场（Battlegrounds）环境中，遍历实体的 keyword tag 时检测到 REBORN，则设置 BACON_REBORN_TOOLTIP 关键词面板以显示复生提示文本。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HAS_BEEN_REBORN | 1336 | 复生触发后的状态标记——随从复活后设置此 tag，区分"有复生"和"已复生过"两种状态 |
| BACON_REBORN_TOOLTIP | 2870 | TooltipPanelManager 中 REBORN 映射到的战场提示 tag |
| DEATHRATTLE | 217 | Card.cs HandlePlayActorDeath 中与 REBORN 并列——先处理亡语死亡，再检查复生 |
| FROZEN | 260 | Actor.cs IsEntityStateBadForDiamondVisuals 中同组检查的视觉状态 tag |
| STEALTH | 191 | Actor.cs 中同组检查的视觉状态 tag |
| DORMANT | 1518 | Actor.cs 中同组检查的视觉状态 tag |
| ENRAGED | 212 | Actor.cs 中同组检查的视觉状态 tag |
| IS_VAMPIRE | 680 | Actor.cs 中同组检查的视觉状态 tag |
| TAUNT | 190 | BattlegroundsZilliaxCardTextBuilder 中同字典的关键词 |
| DIVINE_SHIELD | 194 | BattlegroundsZilliaxCardTextBuilder 中同字典的关键词 |
| WINDFURY | 189 | BattlegroundsZilliaxCardTextBuilder 中同字典的关键词 |
| MAGNETIC | 849 | BattlegroundsZilliaxCardTextBuilder 中同字典的关键词 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不具有复生 |
| 1 | 具有复生——首次被消灭时以 1 点生命值复活 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 166 | 全部 value=1（布尔型关键词）；109 条 isPowerKeywordTag，56 条 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_REBORN`，本地化文本键 `GLOBAL_KEYWORD_REBORN_TEXT` |
| SUBSET_RULE | 1 | subsetId 2221，规则类型 1，按 tagId=1085 min=1 max=1 筛选 |
