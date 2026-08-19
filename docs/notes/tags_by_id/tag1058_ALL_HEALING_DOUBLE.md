# ALL_HEALING_DOUBLE (1058)

## 机制

所有治疗效果的"双倍治疗"计数器。挂载在 Player 实体上，值为整数（累加值，非布尔）。

在治疗量计算中，Entity.GetHealingDouble() 读取此 tag 作为基准双倍治疗值，然后根据伤害/治疗来源类型叠加额外的专属双倍 tag：

- 法术/受法强影响的附魔 → ALL_HEALING_DOUBLE + SPELL_HEALING_DOUBLE
- 英雄技能 → ALL_HEALING_DOUBLE + HERO_POWER_DOUBLE
- 其他来源（随从等） → 仅 ALL_HEALING_DOUBLE

当此 tag 在 Player 上变更时，Player.OnTagChanged 触发 UI 刷新：UpdateHandCardPowersText()（刷新手牌卡牌数值）和 UpdateHeroPowerBigCard()（刷新英雄技能面板）。

### 值的来源

服务端设置（由光环、附魔等效果叠加）。客户端代码中未找到 SetTag 调用。

### 生命周期

对局中随光环/附魔的增减动态变化。Player 的 OnTagChanged 在每次变化时响应式刷新 UI。

## 代码引用

### Entity.cs — `GetHealingDouble()`（行：2753-2770）
```csharp
public int GetHealingDouble()
{
    global::Player controllerForDamageOrHealingBonus = this.GetControllerForDamageOrHealingBonus();
    if (controllerForDamageOrHealingBonus == null)
    {
        return 0;
    }
    int tag = controllerForDamageOrHealingBonus.GetTag(GAME_TAG.ALL_HEALING_DOUBLE);
    if (base.IsSpell() || base.IsLettuceAbilitySpellCasting()
        || this.IsEnchantmentAffectedBySpellPower())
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
从玩家控制器读取 ALL_HEALING_DOUBLE 作为基础值。法术类来源额外叠加 SPELL_HEALING_DOUBLE，英雄技能额外叠加 HERO_POWER_DOUBLE。返回值为整数和：ALL_HEALING_DOUBLE 始终参与计算，法术叠加 SPELL_HEALING_DOUBLE，英雄技能叠加 HERO_POWER_DOUBLE。三类来源互斥（每类只加一个额外 tag + 基础 ALL_HEALING_DOUBLE），非三者独立累加。

### Player.cs — OnTagChanged 处理器（行：1726-1731）
```csharp
if (tag == GAME_TAG.ALL_HEALING_DOUBLE)
{
    this.UpdateHandCardPowersText(false);
    this.UpdateHeroPowerBigCard();
    return;
}
```
tag 值变化时刷新两个 UI 组件：手牌数值文本和英雄技能大卡面板。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELL_HEALING_DOUBLE | 357 | GetHealingDouble() 中叠加：法术来源的治疗翻倍 |
| HERO_POWER_DOUBLE | 366 | GetHealingDouble() 中叠加：英雄技能来源的治疗翻倍 |
| CURRENT_HEALING_POWER | 2333 | 同一计算流程中读取的治疗强度基础值（非双倍） |
| AMOUNT_HEALED_THIS_GAME | 958 | 同为 Player tag 变更处理器中的治疗相关统计 |

## 值语义

**类型**：整数（累加值）

| 值 | 含义 |
|----|------|
| 0 | 无额外双倍治疗——治疗量不翻倍 |
| N (N > 0) | N 层双倍治疗效果——各来源的双倍 tag 值求和后用于治疗量计算 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | GetHealingDouble() 的返回值如何参与最终治疗量公式 | 治疗结算的核心公式在服务端或客户端未反编译到的代码中 | 方法名是 "GetHealingDouble"，返回整数用于治疗量计算；但具体是治疗量乘以 (1+返回值) 还是其他公式，客户端代码未展示 |
| 2 | SPELL_HEALING_DOUBLE(357) 和 HERO_POWER_DOUBLE 是否也是 Player 上的 tag | 代码上下文只读取 controller 的 tag，但未确认这些 tag 是否确实挂载在 Player 上 | 与 ALL_HEALING_DOUBLE 一起从 controllerForDamageOrHealingBonus 读取 |
| 3 | "双倍"是字面意思（×2）还是代表层数 | 代码返回整数求和（非布尔），暗示可以叠加多层 | 若标签名 "DOUBLE" 是字面含义，则 N 层表示乘以 (1+N) 或乘以 2^N，需服务端公式确认 |
