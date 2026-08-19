# HERO_POWER_DOUBLE (366)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag], 2 files, 4 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

HERO_POWER_DOUBLE 是一个数值 tag，挂载在玩家（Player）实体上，控制英雄技能伤害/治疗量的翻倍倍数。当玩家拥有此 tag 且值大于 0 时，其英雄技能的法伤/治疗加成会乘以该倍数值。

它是 SPELLPOWER_DOUBLE (356) 的对应物：法术和受法伤影响的随从效果读取 SPELLPOWER_DOUBLE，而英雄技能读取 HERO_POWER_DOUBLE。两者的计算逻辑完全相同，仅适用的效果类型不同。

读取路径：
- **伤害翻倍**（`Entity.GetDamageBonusDouble()`）：英雄技能（`IsHeroPower()` 返回 true）时读取 HERO_POWER_DOUBLE
- **治疗翻倍**（`Entity.GetHealingDouble()`）：英雄技能时读取 HERO_POWER_DOUBLE，叠加 ALL_HEALING_DOUBLE

值的来源：dbf 无记录（纯运行时 tag）。推测由服务端在特定卡牌效果（如英雄技能强化光环）触发时写入。写入方未在客户端代码中。

## 代码引用

### Entity.cs -- `GetDamageBonusDouble()`（行：2730-2732）
```csharp
if (base.IsHeroPower())
{
    return controllerForDamageOrHealingBonus.GetTag(GAME_TAG.HERO_POWER_DOUBLE);
}
```
英雄技能伤害翻倍的读取：当实体为英雄技能时，从操控者 Player 实体读取 HERO_POWER_DOUBLE 值作为伤害加成倍数。法术走 SPELLPOWER_DOUBLE 路径（前面分支）。

### Entity.cs -- `GetHealingDouble()`（行：2765-2767）
```csharp
if (base.IsHeroPower())
{
    return controllerForDamageOrHealingBonus.GetTag(GAME_TAG.HERO_POWER_DOUBLE) + tag;
}
```
英雄技能治疗翻倍的读取：返回 HERO_POWER_DOUBLE + ALL_HEALING_DOUBLE（`tag` 变量）作为总治疗翻倍倍率。

### Player.cs -- OnTagChanged range check（行：1598-1604）
```csharp
else if (tag <= GAME_TAG.HERO_POWER_DOUBLE)
{
    if (tag != GAME_TAG.MULLIGAN_STATE)
    {
        if (tag - GAME_TAG.SPELLPOWER_DOUBLE > 1)
        {
            if (tag != GAME_TAG.HERO_POWER_DOUBLE)
            {
                return;
            }
```
Player 的 OnTagChanged 中，HERO_POWER_DOUBLE 的枚举值被用作范围检测的上界（`tag <= HERO_POWER_DOUBLE`），然后通过 `tag - SPELLPOWER_DOUBLE > 1` 和 `tag != HERO_POWER_DOUBLE` 逐层筛选。这是利用枚举数值排序的分支跳转，而非读取 HERO_POWER_DOUBLE tag 的值。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLPOWER_DOUBLE | 356 | 同类——法术伤害翻倍，在同一函数中作为法术路径读取，功能对等 |
| SPELL_HEALING_DOUBLE | 357 | 同类——法术治疗翻倍，与 HERO_POWER_DOUBLE 在同一函数的分支中各自覆盖不同效果类型 |
| ALL_HEALING_DOUBLE | 1058 | 叠加——通用治疗翻倍，HERO_POWER_DOUBLE 与其相加得出英雄技能总治疗倍率 |

## 值语义

**类型**：数值（推测为整数倍数）

| 值 | 含义 |
|----|------|
| 0 | 无英雄技能翻倍——按正常公式计算（默认） |
| >0 | 英雄技能翻倍倍数——英雄技能的基础法伤/治疗加成乘以该值 |

推测基于：用法与 SPELLPOWER_DOUBLE 完全一致（同一函数分路径读取），`GetDamageBonusDouble()` 将返回值直接作为倍数使用。具体值域未在客户端代码中验证。
