# LIFESTEAL_DOES_DAMAGE_HINT (1774)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

控制"吸血转而造成伤害"时的视觉提示效果。从名称推断，当具有吸血（Lifesteal）关键词的实体转而直接造成伤害（而非治疗）时，此 tag 触发客户端播放专用的法术特效，向玩家提示吸血效果已转换为伤害。触发写入的具体游戏条件由服务端控制，客户端未暴露。

此 tag 的工作方式与 HEALING_DOES_DAMAGE_HINT（1117）类似——两者都驱动 UI 提示特效，区别在于前者针对治疗转伤害场景，此 tag 专门针对吸血转伤害场景。

客户端有三处消费代码：Entity.cs 中的 OnTagChanged 处理（tag 值变更时更新实时状态）、EntityBase.cs 中的便捷查询方法、以及 Zone.cs 中的 UI 特效控制（鼠标悬停/移出/随从入场时播放或停止特效）。

### 值的来源

dbf 无记录——纯运行时 tag。写入方在服务端（客户端仅有 HasTag 消费），推测由服务端在对局中根据吸血转伤害效果动态设置。具体写入条件客户端不可得。

### 生命周期

对局中由服务端写入，客户端在 OnTagChanged 中读取并缓存到 `m_realTimeLifestealDoesDamageHint`。对局中可能变化——效果生效时设置、失效时清除（从 OnTagChanged 监听推断），客户端不写入此 tag。

## 代码引用

### Entity.cs — `OnTagChanged()` 分支（行：347-350）

```csharp
if (tag == GAME_TAG.LIFESTEAL_DOES_DAMAGE_HINT)
{
    this.SetRealTimeLifestealDoesDamageHint(change.Value);
    return;
}
```

当此 tag 的值发生变化时，将新值传递给 `SetRealTimeLifestealDoesDamageHint`，后者将其转为布尔值缓存。

### Entity.cs — `SetRealTimeLifestealDoesDamageHint()`（行：3296-3299）

```csharp
public void SetRealTimeLifestealDoesDamageHint(int lifestealDoesDamageHint)
{
    this.m_realTimeLifestealDoesDamageHint = (lifestealDoesDamageHint > 0);
}
```

将 tag 值转为布尔标志（> 0 即为 true），存入实时候选状态。

### EntityBase.cs — `HasLifestealDoesDamageHint()`（行：780-783）

```csharp
public bool HasLifestealDoesDamageHint()
{
    return this.HasTag(GAME_TAG.LIFESTEAL_DOES_DAMAGE_HINT);
}
```

便捷查询方法，供其他代码判断实体当前是否处于吸血转伤害状态。

### Zone.cs — `OnLifestealDoesDamageEntityMousedOver()`（行：459-481）

```csharp
public virtual void OnLifestealDoesDamageEntityMousedOver()
{
    if (TargetReticleManager.Get().IsActive())
    {
        return;
    }
    foreach (Card card in this.m_cards)
    {
        if (card.CanPlayLifestealDoesDamageHint())
        {
            Spell actorSpell = card.GetActorSpell(SpellType.HEALING_DOES_DAMAGE_HINT_BURST, true);
            if (actorSpell != null)
            {
                actorSpell.Reactivate();
            }
            Spell actorSpell2 = card.GetActorSpell(SpellType.LIFESTEAL_DOES_DAMAGE_HINT_IDLE, true);
            if (actorSpell2 != null)
            {
                actorSpell2.ActivateState(SpellStateType.BIRTH);
            }
        }
    }
}
```

鼠标悬停到吸血转伤害实体时，遍历区域内所有卡牌，对满足条件的播放 BURST 和 IDLE 法术特效。

### Zone.cs — `OnLifestealDoesDamageEntityMousedOut()`（行：484-497）

```csharp
public virtual void OnLifestealDoesDamageEntityMousedOut()
{
    foreach (Card card in this.m_cards)
    {
        if (!card.GetEntity().HasTag(GAME_TAG.LIFESTEAL_DOES_DAMAGE_HINT))
        {
            Spell actorSpell = card.GetActorSpell(SpellType.LIFESTEAL_DOES_DAMAGE_HINT_IDLE, true);
            if (!(actorSpell == null) && actorSpell.IsActive())
            {
                actorSpell.ActivateState(SpellStateType.DEATH);
            }
        }
    }
}
```

鼠标移出时，清除不拥有此 tag（或其效果已结束）的实体上的提示特效。注意此处的逻辑是**不拥有** tag 才移除特效——对于仍然拥有此 tag 的实体，特效保留。

### GAME_TAG.cs — 枚举定义（行：795）

```csharp
LIFESTEAL_DOES_DAMAGE_HINT = 1774,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HEALING_DOES_DAMAGE_HINT | 1117 | 并列：同类视觉提示 tag，共用 BURST 法术特效。LIFESTEAL 版本增加了 IDLE 特效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无吸血转伤害效果——不显示提示特效 |
| 1 | 吸血转而造成伤害——显示提示特效（BURST + IDLE） |
