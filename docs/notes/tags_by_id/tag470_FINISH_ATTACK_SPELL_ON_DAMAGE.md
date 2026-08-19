# FINISH_ATTACK_SPELL_ON_DAMAGE (470)

## 机制

攻击造成伤害时播放目标法术——当带有此 tag 的实体攻击并造成伤害时，`AttackSpellController` 在伤害结算后触发 Finish Attack Spell（攻击完成法术特效）。这是一个纯视觉/UI tag，不影响实际伤害计算。

### AttackSpellController 检查逻辑

`AttackSpellController.ShouldPlayFinishAttackSpell()` 分三层检查：

1. **非英雄攻击者**：直接检查实体自身是否有 FINISH_ATTACK_SPELL_ON_DAMAGE
2. **英雄攻击者 + CUTSCENE_CARD_TYPE**：直接返回 true（过场动画英雄总是播放）
3. **英雄攻击者 + 武器**：检查英雄装备的武器是否有此 tag

这意味着此 tag 可挂在随从实体或武器实体上，英雄攻击时的判断会递延到武器。

### 值的来源

对局开始时从 EntityDef 初始化。CARD_TAG 中有 1 条记录（cardId 40678, tagValue=1）。

### 生命周期

- 对局开始：从 dbf 初始化
- 攻击造成伤害后：AttackSpellController 检查并触发 finish attack spell

## 代码引用

### GAME_TAG.cs — enum 定义
```csharp
FINISH_ATTACK_SPELL_ON_DAMAGE = 470,
```

### AttackSpellController.cs — 判断是否播放 finish attack spell
```csharp
private bool ShouldPlayFinishAttackSpell()
{
    Card source = base.GetSource();
    if (source == null) return false;
    Entity entity = source.GetEntity();
    if (entity == null) return false;
    // 非英雄攻击者：检查自身
    if (!entity.IsHero())
    {
        return entity.HasTag(GAME_TAG.FINISH_ATTACK_SPELL_ON_DAMAGE);
    }
    // 英雄 + 过场动画类型
    if (entity.HasTag(GAME_TAG.CUTSCENE_CARD_TYPE))
    {
        return true;
    }
    // 英雄攻击者：检查武器
    Player controller = entity.GetController();
    if (controller == null) return false;
    Card weaponCard = controller.GetWeaponCard();
    if (weaponCard == null) return false;
    Entity entity2 = weaponCard.GetEntity();
    return entity2 != null 
        && entity2.HasTag(GAME_TAG.FINISH_ATTACK_SPELL_ON_DAMAGE);
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ATK | 47 | 攻击力——攻击伤害的来源 |
| DAMAGE | 44 | 伤害——FINISH_ATTACK_SPELL_ON_DAMAGE 在伤害结算后触发 |
| CUTSCENE_CARD_TYPE | 1355 | 过场动画卡牌类型——英雄检查中的分支条件 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无额外攻击特效 |
| 1 | 攻击造成伤害后播放 finish attack spell |

dbf 中 1 条记录。

## 未确认汇总

无。AttackSpellController.cs 完整描述了三层检查逻辑。
