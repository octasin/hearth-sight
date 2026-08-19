# RECEIVES_DOUBLE_SPELLDAMAGE_BONUS (404)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 4 records (CARD_TAG.json) | `_query_card_tag.py` → 4 cards
> 🔵 客户端可验证 — HasTag 消费代码存在

## 机制

RECEIVES_DOUBLE_SPELLDAMAGE_BONUS 是一个布尔 tag，标记某个实体在计算法术伤害（spellpower）加成时享受双倍收益。

该 tag 的唯一消费点是 `Entity.GetDamageBonus()` 方法。该方法分两条路径计算伤害加成：

1. **法术/随从路径**（行 2692-2699）：如果实体是法术、随从、或受法术强度影响的附魔，先调用 `TotalSpellpower()` 获取基础法术伤害值，然后检查实体是否有本 tag——如果有，将加成值翻倍（`num *= 2`）。

2. **英雄技能路径**（行 2701-2714）：如果实体是英雄技能且使用 `SpellDamageOnlyCardTextBuilder`（一种将法术伤害应用于英雄技能的文本构建器），同样计算法术伤害值后检查本 tag，有则翻倍（`num3 *= 2`），再叠加到英雄技能伤害加成中。

从 CARD_TAG 数据看，当前有 4 张卡牌被标记为 `isPowerKeywordTag: true`（值均为 1），说明此 tag 作为关键词标记在卡牌数据中预设，而非运行时动态计算。

### 值的来源

dbf 静态配置——4 张卡牌在 CARD_TAG 中预设 `tagValue=1`。客户端仅通过 `HasTag` 检查，未发现 SetTag 调用。

### 生命周期

对局开始即由卡牌数据确定，对局中不变化。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1219）
```csharp
RECEIVES_DOUBLE_SPELLDAMAGE_BONUS,
```

### Entity.cs — `GetDamageBonus()` 法术路径（行：2692-2699）
```csharp
if (base.IsSpell() || base.IsMinion() || base.IsLettuceAbilitySpellCasting() || this.IsEnchantmentAffectedBySpellPower())
{
    int num = controllerForDamageOrHealingBonus.TotalSpellpower(this, base.GetSpellSchool());
    if (base.HasTag(GAME_TAG.RECEIVES_DOUBLE_SPELLDAMAGE_BONUS))
    {
        num *= 2;
    }
    return num;
}
```
法术/随从的伤害加成计算。先取基础法术伤害值，再用 `HasTag` 检查本 tag 决定是否翻倍。

### Entity.cs — `GetDamageBonus()` 英雄技能路径（行：2701-2714）
```csharp
if (base.IsHeroPower())
{
    int num2 = controllerForDamageOrHealingBonus.GetTag(GAME_TAG.CURRENT_HEROPOWER_DAMAGE_BONUS);
    if (this.GetCardTextBuilder() is SpellDamageOnlyCardTextBuilder)
    {
        int num3 = controllerForDamageOrHealingBonus.TotalSpellpower(this, base.GetSpellSchool());
        if (base.HasTag(GAME_TAG.RECEIVES_DOUBLE_SPELLDAMAGE_BONUS))
        {
            num3 *= 2;
        }
        num2 += num3;
    }
    return num2;
}
```
英雄技能的伤害加成计算。仅当使用 `SpellDamageOnlyCardTextBuilder` 时，法术伤害部分才参与计算；本 tag 决定法术伤害部分是否翻倍。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_HEROPOWER_DAMAGE_BONUS | 395 | 同一方法 `GetDamageBonus()` 中相邻，英雄技能路径先读它再读本 tag |
| SPELLPOWER | 129 | `TotalSpellpower()` 计算的基础值来源，本 tag 对其进行条件翻倍 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无效果——法术伤害值不变 |
| 1（或非零） | 实体享受双倍法术伤害加成 |

**dbf**：4 张卡牌有记录，均为 `tagValue=1`，属于 `isPowerKeywordTag` 类型的关键词标记。cardId: 2572, 79273, 90335, 123009。
