# SQUELCH_LIFETIME_EFFECTS (1350)

## 机制

此 tag 用于压制（squelch）卡牌的 lifetime 效果播放。设置在 GameEntity 上，当对局实体携带此 tag 时，所有卡牌的 `ActivateLifetimeEffects()` 方法提前返回，不播放出场视觉特效。

Lifetime effects 是卡牌进入战场时附加的持续视觉法术（spell），例如随从入场动画、光环视觉效果等。在某些需要对局级别抑制视觉效果的阶段，此 tag 提供了一个全局限流开关——GameEntity 有此 tag 时全局跳过所有 lifetime 效果激活。

### 值的来源

CARD_TAG 中无记录（0 条）。此 tag 不在 dbf 静态表中预设，客户端仅消费不产生。设置来源和时机未在客户端代码中找到。

### 生命周期

客户端每次卡牌激活 lifetime 效果时检查此 tag 的当前值。设置和清除的具体时机未在客户端代码中找到。

## 代码引用

### Card.cs — `ActivateLifetimeEffects()`（行：2099-2124）
```csharp
public void ActivateLifetimeEffects()
{
    if (this.m_lifetimeEffect == null)
    {
        return;
    }
    if (this.m_entity.IsSilenced() || this.m_entity.HasTag(GAME_TAG.CARD_DOES_NOTHING) || 
        this.WillSuppressCustomSpells() || this.WillSuppressCustomLifetimeSpells())
    {
        return;
    }
    GameState gameState = GameState.Get();
    GameEntity gameEntity = (gameState != null) ? gameState.GetGameEntity() : null;
    if (gameEntity != null && gameEntity.HasTag(GAME_TAG.SQUELCH_LIFETIME_EFFECTS))
    {
        return;
    }
    Spell spell = this.m_lifetimeEffect.GetSpell(true);
    if (spell != null)
    {
        spell.Deactivate();
        spell.ActivateState(SpellStateType.BIRTH);
    }
    if (this.m_lifetimeEffect.GetSoundSpells(true) != null)
    {
        this.ActivateSoundSpellList(this.m_lifetimeEffect.GetSoundSpells(true));
    }
}
```
按顺序检查四个提前返回条件后（lifetimeEffect 为空、实体被沉默、CARD_DOES_NOTHING、自定义法术抑制），再检查 GameEntity 是否有 SQUELCH_LIFETIME_EFFECTS tag。若有则直接返回，不激活 lifetime 法术效果。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARD_DOES_NOTHING | 1019 | 同一方法中检查——若卡牌有此 tag，同样跳过 lifetime 效果（单卡级别） |
| SILENCE | 339 | 相关机制——被沉默的实体也跳过 lifetime 效果（通过 `IsSilenced()` 检查） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或未设置 | 正常播放 lifetime 效果 |
| 1 | 压制所有 lifetime 效果，全局不播放 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 此 tag 具体在什么场景下被设置和清除 | 客户端代码仅 HasTag 读取，无 SetTag 调用；无调用链显示触发方 | 需要在对局级别抑制 lifetime 效果的阶段（如批量入场场景） |
| 2 | tag 由谁设置（服务端还是客户端逻辑） | 客户端仅 HasTag 读取，无 SetTag 调用 | 可能是服务端通过 tag 变更推送，也可能是未在搜索范围内的客户端设置逻辑 |
