# AFFECTED_BY_SPELL_POWER (370)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 144 records (CARD_TAG.json) | `_query_card_tag.py` -> 144 cards

## 机制

AFFECTED_BY_SPELL_POWER 是一个布尔标记 tag，标记某张卡牌的效果是否受法术伤害（Spell Power）加成影响。拥有此 tag 的卡牌（随从、法术、英雄技能等），其伤害或治疗量会随操控者的法伤值而变化。

触发时机：在 `EntityBase.IsAffectedBySpellPower()` 中通过 HasTag 查询。此方法是伤害和治疗翻倍计算的**前置条件**——在 `GetDamageBonusDouble()` 和 `GetHealingDouble()` 中，`IsEnchantmentAffectedBySpellPower()` 调用最终检查此 tag，决定该实体是否参与法伤翻倍计算。

值的来源：dbf 中有 144 条 CARD_TAG 记录，全部值为 1。说明这是一个在卡牌数据中静态配置的属性 tag——卡牌设计师在 dbf 中标记哪些卡牌受法伤影响。不是运行时动态写入的。

## 代码引用

### EntityBase.cs -- `IsAffectedBySpellPower()`（行：762-764）
```csharp
public bool IsAffectedBySpellPower()
{
    return this.HasTag(GAME_TAG.AFFECTED_BY_SPELL_POWER);
}
```
布尔条件封装：检查实体是否被标记为受法伤影响。此方法被 `GetDamageBonusDouble()` 和 `GetHealingDouble()` 中的 `IsEnchantmentAffectedBySpellPower()` 间接调用，作为 SPELLPOWER_DOUBLE 和 SPELL_HEALING_DOUBLE 翻倍计算的前置条件。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLPOWER_DOUBLE | 356 | 下游——AFFECTED_BY_SPELL_POWER 是法伤翻倍计算的前置条件，决定 SPELLPOWER_DOUBLE 是否参与 |
| SPELL_HEALING_DOUBLE | 357 | 下游——同为法伤翻倍计算的前置条件，决定治疗翻倍是否生效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不受法伤影响——法伤加成不对此卡牌生效 |
| 1 | 受法伤影响——法伤加成会对此卡牌的伤害/治疗生效 |

dbf 中 144 条记录全部值为 1，确认此 tag 为布尔标记——卡牌要么受法伤影响（tag 存在且为 1），要么不受（tag 不存在或为 0）。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 144 | 全部值为 1；0 isReferenceTag；0 isPowerKeywordTag |

144 张卡牌在 dbf 中被静态标记为受法伤影响。这是卡牌设计师在数据层配置的属性，非运行时动态设置。
