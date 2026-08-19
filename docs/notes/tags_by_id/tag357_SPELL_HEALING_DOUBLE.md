# SPELL_HEALING_DOUBLE (357)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

SPELL_HEALING_DOUBLE 是一个数值 tag，挂载在玩家（Player）实体上，控制法术治疗量的翻倍倍数。它和 ALL_HEALING_DOUBLE 配合使用：对于法术类效果，总治疗翻倍倍率 = SPELL_HEALING_DOUBLE + ALL_HEALING_DOUBLE；对于非法术效果，仅使用 ALL_HEALING_DOUBLE。

触发时机：在 `Entity.GetHealingDouble()` 中读取——计算实体的治疗翻倍倍率时，从当前操控者的 Player 实体读取该 tag 值。仅当实体为法术（`IsSpell()`）、佣兵技能法术（`IsLettuceAbilitySpellCasting()`）或受法伤影响的随从效果（`IsEnchantmentAffectedBySpellPower()`）时，SPELL_HEALING_DOUBLE 才参与计算。英雄技能走 HERO_POWER_DOUBLE 路径。

值的来源：dbf 无记录（纯运行时 tag），推测由服务端在特定卡牌效果触发时写入。写入方未在客户端代码中。

## 代码引用

### Entity.cs -- `GetHealingDouble()`（行：2753-2769）
```csharp
public int GetHealingDouble()
{
    global::Player controllerForDamageOrHealingBonus = this.GetControllerForDamageOrHealingBonus();
    if (controllerForDamageOrHealingBonus == null)
    {
        return 0;
    }
    int tag = controllerForDamageOrHealingBonus.GetTag(GAME_TAG.ALL_HEALING_DOUBLE);
    if (base.IsSpell() || base.IsLettuceAbilitySpellCasting() || this.IsEnchantmentAffectedBySpellPower())
    {
        return controllerForDamageOrHealingBonus.GetTag(GAME_TAG.SPELL_HEALING_DOUBLE) + tag;
    }
    if (base.IsHeroPower())
    {
        return controllerForDamageOrHealingBonus.GetTag(GAME_TAG.HERO_POWER_DOUBLE) + tag;
    }
    return tag;
}
```
治疗翻倍倍率的核心计算入口。法术和受法伤影响的随从效果的翻倍倍率 = SPELL_HEALING_DOUBLE + ALL_HEALING_DOUBLE；英雄技能 = HERO_POWER_DOUBLE + ALL_HEALING_DOUBLE；其他效果仅受 ALL_HEALING_DOUBLE 控制。SPELL_HEALING_DOUBLE 提供法术专属的额外治疗倍率层。

### GAME_TAG.cs -- 枚举定义（行：1131）
```csharp
SPELL_HEALING_DOUBLE,
```
注意：枚举值隐式自增为 357（前一项 SPELLPOWER_DOUBLE = 356）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ALL_HEALING_DOUBLE | 1058 | 同类叠加——通用治疗翻倍，SPELL_HEALING_DOUBLE 与其相加得出法术类效果的总倍率 |
| SPELLPOWER_DOUBLE | 356 | 同类——法术伤害翻倍，在相邻函数 `GetDamageBonusDouble()` 中以相同模式读取 |
| HERO_POWER_DOUBLE | 366 | 同类——英雄技能翻倍，在同一函数中作为非法术路径读取 |

## 值语义

**类型**：数值（推测为整数倍数）

| 值 | 含义 |
|----|------|
| 0 | 无专属法术治疗翻倍——仅依赖 ALL_HEALING_DOUBLE（默认） |
| >0 | 法术类效果的总治疗翻倍倍率 = 该值 + ALL_HEALING_DOUBLE |

推测基于：代码中 `GetTag(GAME_TAG.SPELL_HEALING_DOUBLE)` 与 `tag`（ALL_HEALING_DOUBLE 值）相加返回，SPELLPOWER_DOUBLE 的模式相同。具体值域未在客户端代码中验证。
