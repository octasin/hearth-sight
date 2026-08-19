# DIVINE_SHIELD (194)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 6 files, 16 call sites
> `_query_dbf_tag.py` → 640 records (CARD_TAG 616 + KEYWORD_TEXT 1 + MODIFIED_LETTUCE_ABILITY_CARD_TAG 12 + SUBSET_RULE 11) | `_query_card_tag.py` → 616 cards

## 机制

DIVINE_SHIELD 是一个关键词 tag，使随从免疫下一次受到的伤害。伤害免疫后圣盾破裂（tag 被移除）。这是炉石最常用的防御性关键词之一。

客户端消费场景最密集的 tag 之一——不仅在 EntityBase 有封装查询方法，Actor 中有多处（6 个调用点）检查圣盾状态来更新卡牌视觉特效，Entity.cs 中有多处（6 个调用点）处理实时/延迟圣盾 tag 变化。

值完全由服务端控制。客户端只读不写。

### 值的来源

dbf 静态数据：616 张卡牌在 CARD_TAG 中预设有 DIVINE_SHIELD=1。KEYWORD_TEXT 提供本地化文本。12 条 MODIFIED_LETTUCE_ABILITY_CARD_TAG 用于佣兵模式。

### 生命周期

- **写入**：服务端通过效果赋予或 dbf 加载
- **读取**：EntityBase 查询、Actor 视觉更新（6 处）、Entity 实时 tag 变化处理（6 处）、Rewind 回滚、教程面板
- **变化**：受到伤害后自动移除；可被效果赋予/移除
- **持久性**：持续到被击破、被移除或离开战场

## 代码引用

### EntityBase.cs — `HasDivineShield()`（行：344-347）

```csharp
public bool HasDivineShield()
{
    return this.HasTag(GAME_TAG.DIVINE_SHIELD);
}
```

简洁的封装方法。

### Entity.cs — `OnRealTimeTagChanged()`（行：123-178）

```csharp
public virtual void OnRealTimeTagChanged(Network.HistTagChange change)
{
    GAME_TAG tag = (GAME_TAG)change.Tag;
    if (tag <= GAME_TAG.HEALING_DOES_DAMAGE_HINT)
    {
        if (tag <= GAME_TAG.ZONE_POSITION)
        {
            if (tag <= GAME_TAG.DIVINE_SHIELD)
            {
                // ... PREMIUM, DAMAGE, HEALTH handling ...
                case GAME_TAG.ATK:
                    this.SetRealTimeAttack(change.Value);
                    return;
                case GAME_TAG.COST:
                    this.SetRealTimeCost(change.Value);
                    return;
                case GAME_TAG.ZONE:
                    this.SetRealTimeZone(change.Value);
                    return;
                // ...
                if (tag == GAME_TAG.SPELLPOWER)
                {
                    this.SetRealTimeHasSpellpower(change.Value);
                    return;
                }
                if (tag != GAME_TAG.DIVINE_SHIELD)
                {
                    return;
                }
                this.SetRealTimeDivineShield(change.Value);
                return;
```

在实时 tag 变化处理中，DIVINE_SHIELD 与 ATK、COST、ZONE 等核心 tag 在同一条分支链中。圣盾变化通过 `SetRealTimeDivineShield()` 立即更新视觉。

### Actor.cs — 圣盾死亡特效（行：5708-5732）

```csharp
if (tagChanged == GAME_TAG.DIVINE_SHIELD_DAMAGE && newValue == entity.GetTag(GAME_TAG.DIVINE_SHIELD))
{
    this.m_lastDivineShieldEmpowered = false;
}
if (spell.GetActiveState() == SpellStateType.DEATH)
{
    return;
}
if (entity.GetTag(GAME_TAG.ZONE) == 6)
{
    if (this.m_divineShieldFunction != null)
    {
        base.StopCoroutine(this.m_divineShieldFunction);
    }
    this.ActivateSpellDeathState(SpellType.DIVINE_SHIELD);
    return;
}
if (tagChanged == GAME_TAG.DIVINE_SHIELD && oldValue != 0 && newValue != 0)
{
    if (this.m_divineShieldFunction != null)
    {
        base.StopCoroutine(this.m_divineShieldFunction);
    }
```

Actor 中圣盾的视觉处理有复杂的逻辑：检查 `DIVINE_SHIELD_DAMAGE` 是否与当前圣盾值相等（强化圣盾检测）、检查实体是否在坟场（zone 6，播放死亡特效）、以及圣盾值变化时的协程管理。这是所有关键词中视觉处理最复杂的一个。

### Actor.cs — 实体高亮状态（行：1655-1668）

```csharp
bool flag = this.m_entity.HasTag(GAME_TAG.ENRAGED);
bool flag2 = this.m_entity.HasTag(GAME_TAG.IS_VAMPIRE);
bool flag3 = this.m_entity.HasTag(GAME_TAG.HEAVILY_ARMORED);
bool flag4 = this.m_entity.HasTag(GAME_TAG.IMMUNE);
bool flag5 = this.m_entity.HasTag(GAME_TAG.ELUSIVE);
bool flag6 = this.m_entity.HasTag(GAME_TAG.DIVINE_SHIELD);
bool flag7 = this.m_entity.HasTag(GAME_TAG.STEALTH);
bool flag8 = this.m_entity.HasTag(GAME_TAG.FROZEN);
```

Actor 在一次扫描中检查 10 个状态 tag 来决定复合视觉表现。DIVINE_SHIELD 是其中之一——圣盾状态影响卡牌的光晕/高亮效果。

### BattlegroundsZilliaxCardTextBuilder.cs — 奇利亚斯模块（行：123-126）

```csharp
{
    107911,
    GAME_TAG.DIVINE_SHIELD
},
```

酒馆战棋奇利亚斯模块 ID 107911 映射到 DIVINE_SHIELD。

### RewindGameSpellController.cs — 优先恢复列表

DIVINE_SHIELD 在 Rewind 优先级列表中排在第 8 位（ZONE/ZONE_POSITION/DAMAGE/HEALTH/ATK/SILENCED/IMMUNE 之后）——优先级高于 TAUNT 和 REBORN 等关键词。

### TutorialKeywordManager.cs — 教程关键词面板

与 TAUNT、STEALTH 等并列的教程关键词列表。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DIVINE_SHIELD_DAMAGE | 3859 | Actor 中检查强化圣盾时使用，与 DIVINE_SHIELD 组合判断 |
| TAUNT | 190 | 同教程和 Rewind 优先列表中的防御关键词；圣盾+嘲讽是标准防御组合 |
| IMMUNE | 240 | Rewind 列表中圣盾之后的下一个 tag |
| SILENCED | 188 | 沉默后圣盾消失；Rewind 中 SILENCED 在 DIVINE_SHIELD 之前恢复 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不设 | 无圣盾 |
| 1 | 有圣盾——免疫下一次受到的伤害 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 616 | 616 张卡牌挂 DIVINE_SHIELD=1 |
| KEYWORD_TEXT | 1 | 本地化关键词文本 |
| MODIFIED_LETTUCE_ABILITY_CARD_TAG | 12 | 佣兵模式能力值变体 |
| SUBSET_RULE | 11 | 卡牌子集筛选规则 |
