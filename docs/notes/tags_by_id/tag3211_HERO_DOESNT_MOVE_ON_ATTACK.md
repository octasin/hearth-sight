# HERO_DOESNT_MOVE_ON_ATTACK (3211)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 33 records (CARD_TAG.json) | `_query_card_tag.py` → 33 cards
> 🔵 客户端可验证

## 机制

此 tag 标记**英雄攻击时不移动**——即英雄使用静态攻击动画，而非冲向目标的动画。当英雄实体带有此 tag 时，攻击动画控制器（`AttackSpellController`）不会将英雄从原位移动到目标面前，而是让英雄原地播放攻击特效，目标受到伤害。

客户端唯一消费点在 `AttackSpellController` 的攻击流程中：当攻击方是英雄且带有此 tag 时，跳过移动逻辑、移除所有攻击目标、添加单个 target、注册静态攻击完成回调。正常流程（无此 tag 时）则是先移动 source 到 target 位置再播放攻击。

此 tag 是一个 **dbf 静态配置属性**：33 张英雄卡牌在 CARD_TAG 中配置了此 tag，值统一为 1。这意味着哪些英雄使用静态攻击动画在设计时已确定，不是运行时动态变化的。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——33 张卡牌，值均为 1（布尔，表示启用静态攻击）。客户端在攻击动画播放时读取。

### 生命周期

卡牌在 dbf 中静态配置此 tag，对局中不会变化。客户端在每次英雄攻击时读取（`AttackSpellController` 在处理攻击时检查）。

## 代码引用

### AttackSpellController.cs — 攻击动画处理（行：233-253）

```csharp
if (flag && entity.IsHero())
{
    this.m_sourceAttackSpell.ActivateState(SpellStateType.IDLE);
    this.FinishEverything();
    return;
}
if (entity.IsHero() && entity.HasTag(GAME_TAG.HERO_DOESNT_MOVE_ON_ATTACK))
{
    this.m_sourceAttackSpell.RemoveAllTargets();
    this.m_sourceAttackSpell.AddTarget(target.gameObject);
    this.m_sourceAttackSpell.AddStateFinishedCallback(new ISpellCallbackHandler<Spell>.StateFinishedCallback(this.OnStaticHeroSourceAttackStateFinished));
    return;
}
this.m_sourcePos = source.transform.position;
this.m_sourceToTarget = target.transform.position - this.m_sourcePos;
Vector3 impactPos = this.ComputeImpactPos();
source.SetDoNotSort(!flag);
this.MoveSourceToTarget(source, entity, impactPos);
```

逻辑分支：
1. 先处理特殊情况（`flag && entity.IsHero()`）直接结束。
2. 检查此 tag——如果是英雄且持有此 tag，使用静态攻击模式：移除所有 target、添加单个目标、注册静态攻击回调 `OnStaticHeroSourceAttackStateFinished`，不移动 source 到 target。
3. 无此 tag 的正常流程（代码后续行）：计算 source/target 位置差异、调用 `MoveSourceToTarget` 播放移动+攻击动画。

### GAME_TAG.cs — 枚举定义（行：507）

```csharp
HERO_DOESNT_MOVE_ON_ATTACK = 3211,
```

## 关联 tag

无明确的关联 tag。此 tag 的功能独立——仅在攻击动画中控制英雄是否执行移动动画。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 英雄攻击时执行正常的移动+攻击动画 |
| 1 | 英雄攻击时不移动，使用静态攻击动画 |

### CARD_TAG 记录

33 张卡牌带有此 tag，值均为 1。例如：卡牌 ID 126110、127651、116137 等（共 33 张）。
