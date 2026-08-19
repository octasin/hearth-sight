# SPELLPOWER_DOUBLE (356)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag, HasTag], 3 files, 4 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

SPELLPOWER_DOUBLE 是一个数值 tag，挂载在玩家（Player）实体上，控制法术伤害的翻倍倍数。当玩家拥有此 tag 且值大于 0 时，其法术伤害计算会乘以该倍数值。

触发时机：在 `Entity.GetDamageBonusDouble()` 中读取——计算法术/英雄技能的伤害加成倍率时，从当前操控者的 Player 实体读取 SPELLPOWER_DOUBLE 值，用于翻倍法术伤害的基础加成。对于英雄技能，读取 HERO_POWER_DOUBLE 替代。

运行时缓存：Entity 的 tag 变更处理中（OnTagChanged），当 SPELLPOWER_DOUBLE 变化时调用 `SetRealTimeSpellpowerDouble(change.Value)` 实时更新缓存值，确保伤害计算使用最新数据。

值的来源：dbf 无记录（纯运行时 tag），推测由服务端在特定卡牌效果（如"法术伤害翻倍"类光环或战吼）触发时写入。写入方未在客户端代码中。`EntityBase.HasSpellPowerDouble()` 封装了 HasTag 检查，表明此 tag 也可作为布尔条件使用（非零即为拥有法伤翻倍）。

## 代码引用

### Entity.cs -- OnTagChanged handler（行：228-230）
```csharp
if (tag == GAME_TAG.SPELLPOWER_DOUBLE)
{
    this.SetRealTimeSpellpowerDouble(change.Value);
    return;
}
```
tag 值变更时的实时缓存更新：当 SPELLPOWER_DOUBLE 变化时，立即将新值写入实体的运行时缓存，供后续伤害计算快速读取。

### Entity.cs -- `GetDamageBonusDouble()`（行：2719-2735）
```csharp
public int GetDamageBonusDouble()
{
    global::Player controllerForDamageOrHealingBonus = this.GetControllerForDamageOrHealingBonus();
    if (controllerForDamageOrHealingBonus == null)
    {
        return 0;
    }
    if (base.IsSpell() || base.IsLettuceAbilitySpellCasting() || this.IsEnchantmentAffectedBySpellPower())
    {
        return controllerForDamageOrHealingBonus.GetTag(GAME_TAG.SPELLPOWER_DOUBLE);
    }
    if (base.IsHeroPower())
    {
        return controllerForDamageOrHealingBonus.GetTag(GAME_TAG.HERO_POWER_DOUBLE);
    }
    return 0;
}
```
伤害翻倍倍率的核心计算入口。法术和受法伤影响的随从效果读 SPELLPOWER_DOUBLE，英雄技能读 HERO_POWER_DOUBLE。返回值来自操控者 Player 实体的 tag 值，即翻倍倍数。

### EntityBase.cs -- `HasSpellPowerDouble()`（行：768-771）
```csharp
public bool HasSpellPowerDouble()
{
    return this.HasTag(GAME_TAG.SPELLPOWER_DOUBLE);
}
```
布尔条件封装：判断当前实体是否拥有法伤翻倍效果（tag 值非零即视为 true）。供其他系统以条件判断形式查询。

### Player.cs -- OnTagChanged range check（行：1598-1602）
```csharp
else if (tag <= GAME_TAG.HERO_POWER_DOUBLE)
{
    if (tag != GAME_TAG.MULLIGAN_STATE)
    {
        if (tag - GAME_TAG.SPELLPOWER_DOUBLE > 1)
```
Player 实体的 OnTagChanged 中，SPELLPOWER_DOUBLE 的枚举值被用作数值范围检测的参考点：利用 `tag - GAME_TAG.SPELLPOWER_DOUBLE > 1` 判断 tag ID 是否落在 SPELLPOWER_DOUBLE 和 HERO_POWER_DOUBLE 之间的特定区间。这不是读取 tag 值，而是利用枚举的数值排序做分支跳转。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HERO_POWER_DOUBLE | 366 | 同类——英雄技能翻倍倍率，与 SPELLPOWER_DOUBLE 在同一函数中分路径读取 |
| ALL_HEALING_DOUBLE | 1058 | 同类——治疗翻倍，SPELL_HEALING_DOUBLE 相邻枚举值，同属翻倍效果体系 |
| AFFECTED_BY_SPELL_POWER | -- | 前置条件——`IsEnchantmentAffectedBySpellPower()` 决定 SPELLPOWER_DOUBLE 是否参与计算 |

## 值语义

**类型**：数值（推测为整数倍数）

| 值 | 含义 |
|----|------|
| 0 | 无法伤翻倍——法术伤害按正常公式计算（默认） |
| >0 | 法伤翻倍倍数——法术的基础法伤加成乘以该值 |

推测基于：`GetDamageBonusDouble()` 的返回值直接作为法伤加成的倍数使用，`HasSpellPowerDouble()` 的布尔语义暗示非零即为有效。具体值域未在客户端代码中验证。
