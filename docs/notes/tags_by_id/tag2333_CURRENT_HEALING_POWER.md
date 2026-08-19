# CURRENT_HEALING_POWER (2333)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

CURRENT_HEALING_POWER 是玩家（Player）实体上的运行时数值 tag，表示当前累计的法术治疗加成。该值由光环效果（aura）累加计算，客户端只负责读取，写入方未在客户端代码中。

`Entity.GetHealingBonus()` 读取控制者的 CURRENT_HEALING_POWER 作为治疗量加成。该方法与 `GetSpellBonus()`（读 `TotalSpellpower()` 计算法强）结构对称——都是向控制者 Player 查询对应的加成值。适用条件为：随从、法术、英雄技能、佣兵技能，以及被标记为"受法强影响"的附魔。

Player 的 tag 变更回调将 CURRENT_HEALING_POWER 纳入 UI 刷新范围：值变化时触发 `UpdateHandCardPowersText(false)`（通过 `goto IL_3CA` 分支），确保治疗加成的视觉反馈（如手牌中的治疗量预测数值）实时刷新。

## 代码引用

### Entity.cs — `GetHealingBonus()`（行：2738-2750）
```csharp
public int GetHealingBonus()
{
    global::Player controllerForDamageOrHealingBonus = this.GetControllerForDamageOrHealingBonus();
    if (controllerForDamageOrHealingBonus == null)
    {
        return 0;
    }
    if (base.IsMinion() || base.IsSpell() || base.IsHeroPower() || base.IsLettuceAbilitySpellCasting() || this.IsEnchantmentAffectedBySpellPower())
    {
        return controllerForDamageOrHealingBonus.GetTag(GAME_TAG.CURRENT_HEALING_POWER);
    }
    return 0;
}
```
Entity 的治疗加成查询。与控制者存在且实体类型匹配时，返回 Player 上的 CURRENT_HEALING_POWER 值。

### Player.cs — `OnTagChanged` 处理（行：1669-1680）
```csharp
if (tag > GAME_TAG.CURRENT_SPELLPOWER_PHYSICAL)
{
    if (tag <= GAME_TAG.CURRENT_HEALING_POWER)
    {
        if (tag != GAME_TAG.CORPSES)
        {
            if (tag - GAME_TAG.CURRENT_TEMP_SPELLPOWER_ARCANE > 8 && tag != GAME_TAG.CURRENT_HEALING_POWER)
            {
                return;
            }
            goto IL_3CA;
        }
    }
```
Player 的 tag 变更处理器中的数值 tag 区间分支。CURRENT_HEALING_POWER 位于 `CURRENT_SPELLPOWER_PHYSICAL` 之后、`HERO_ATTACK_GIVEN_ADDITIONAL` 之前的范围内，值变化时跳转至 `IL_3CA`（行 1738），触发 `UpdateHandCardPowersText(false)` 刷新手牌法术强度/治疗数值显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|------|---------|
| HEALING_DOES_DAMAGE | 326 | 治疗转伤害判定——与 CURRENT_HEALING_POWER 搭配使用 |
| SPELL_HEALING_DOUBLE | 357 | 法术治疗翻倍——GetHealingDouble() 法术分支读取（auto-increment from SPELLPOWER_DOUBLE=356） |
| ALL_HEALING_DOUBLE | 1058 | 治疗翻倍——GetHealingDouble() 同时读取此 tag |
| HERO_POWER_DOUBLE | 366 | 英雄技能治疗翻倍——GetHealingDouble() 英雄技能分支读取 |
| CURRENT_HEROPOWER_DAMAGE_BONUS | 395 | 英雄技能伤害加成——GetSpellBonus() 英雄技能分支读取的对称 tag（auto-increment from BURNING=392） |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无治疗加成 |
| N (N > 0) | 累计治疗加成 +N（由光环等效果累加） |

写入方由服务端控制（光环效果计算）。dbf 无记录——纯运行时 tag。
