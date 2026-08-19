# HEROPOWER_DAMAGE (396)

## 机制

标记英雄技能的基础伤害值——存储在英雄技能实体上，表示该技能能造成的基础伤害数字。这是一个**能力标记**（power keyword tag），而非数值伤害量：值为 1 表示"此英雄技能具有伤害能力"，客户端据此显示法术强度提示气泡（SPELL_POWER_HINT_BURST）。

### 与 CURRENT_HEROPOWER_DAMAGE_BONUS 的区别

- **HEROPOWER_DAMAGE (396)**：技能自身的静态标记——"这个英雄技能能造成伤害"
- **CURRENT_HEROPOWER_DAMAGE_BONUS (395)**：实时动态加成——受法术强度等效果影响后的当前增伤值

客户端通过 `HasHeroPowerDamage()` 判断是否展示法术强度 buff 提示气泡。当英雄技能同时具有 HEROPOWER_DAMAGE 且当前存在 CURRENT_HEROPOWER_DAMAGE_BONUS 时，客户端激活 SPELL_POWER_HINT_BURST 法术特效。

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 4 条记录——仅有能造成伤害的英雄技能才带此标记（如法师的火焰冲击、猎人的稳固射击），不造成伤害的英雄技能（如牧师的次级治疗术）不带此标记。

### 生命周期

- 对局开始：从 dbf 中的 HEROPOWER_DAMAGE 值初始化
- 对局中：值不变（静态标记，不被 buff/debuff 修改）
- 客户端：通过 HasHeroPowerDamage() 查询，决定是否展示法术强度交互 UI

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
HEROPOWER_DAMAGE = 396,
```

### EntityBase.cs — 查询英雄技能是否有伤害
```csharp
public bool HasHeroPowerDamage()
{
    return this.HasTag(GAME_TAG.HEROPOWER_DAMAGE);
}
```

### Card.cs — 法术强度提示气泡显示
```csharp
bool flag = this.m_entity.HasSpellPower() || this.m_entity.HasSpellPowerDouble();
bool flag2 = this.m_entity.HasHeroPowerDamage();
if (flag || flag2)
{
    Spell actorSpell5 = this.GetActorSpell(SpellType.SPELL_POWER_HINT_BURST, true);
    // ... activate spell
}
```

### Card.cs — CURRENT_HEROPOWER_DAMAGE_BONUS 视觉效果
```csharp
if (controller.HasTag(GAME_TAG.CURRENT_HEROPOWER_DAMAGE_BONUS) && controller.IsHeroPowerAffectedByBonusDamage())
{
    this.m_actor.ActivateSpellBirthState(SpellType.CURRENT_HEROPOWER_DAMAGE_BONUS);
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_HEROPOWER_DAMAGE_BONUS | 395 | 当前英雄技能伤害加成——动态值，HEROPOWER_DAMAGE 的实时配合标记 |
| SPELLPOWER | 184 | 法术强度——影响 CURRENT_HEROPOWER_DAMAGE_BONUS 的来源之一 |
| HERO_POWER | 116 | 英雄技能标记——英雄技能实体同时带此标记 |

## 值语义

**类型**：布尔（power keyword tag）

| 值 | 含义 |
|----|------|
| 0 | 英雄技能不造成伤害（如治疗技能） |
| 1 | 英雄技能能造成伤害（如法师火焰冲击） |

dbf 中 4 条记录，全部为 `isPowerKeywordTag=1, tagValue=1`。

## 未确认汇总

无。HEROPOWER_DAMAGE 的代码路径在 EntityBase → Card 链条中完整可追踪。
