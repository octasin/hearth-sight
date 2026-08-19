# HEALING_DOES_DAMAGE_HINT (1117)

## 机制

"治疗转为伤害"的视觉提示标记。挂载在实体（Entity）上，布尔型 tag。

EntityBase.HasHealingDoesDamageHint() 封装了对本 tag 的 HasTag 检查。Card.cs 中的多个代码路径消费此方法，控制 HEALING_DOES_DAMAGE_HINT_BURST 和 HEALING_DOES_DAMAGE_HINT_IDLE 两个 Spell 特效的激活/停用：

- **鼠标悬停进入**：若 tag 存在，激活 BURST 特效和 IDLE 特效
- **鼠标悬停退出**：若 tag 存在，停用特效并通知 ZoneMgr
- **随从入场**：若 tag 存在，通知 ZoneMgr 入场
- **卡牌移动/移除**：停用特效（清理）

此 tag 是纯 UI 标记——本身不改变游戏逻辑或治疗计算方式，仅用于向玩家视觉提示"你手中的治疗牌现在会造成伤害"（通常表现为卡牌边框变红或治疗数字显示为红色闪电效果）。

### 值的来源

服务端设置（由光环效果触发——例如某随从的"你的治疗变为伤害"光环生效时，服务端在手牌中的治疗法术/随从上设置此 tag）。客户端代码中未找到 SetTag 调用。

### 生命周期

对局中随光环效果的增减动态变化。tag 变化时通过 Entity.OnRealTimeTagChanged 实时响应。

## 代码引用

### EntityBase.cs — `HasHealingDoesDamageHint()`（行：774-777）
```csharp
public bool HasHealingDoesDamageHint()
{
    return this.HasTag(GAME_TAG.HEALING_DOES_DAMAGE_HINT);
}
```
封装 HasTag 检查的便捷方法。

### Card.cs — 鼠标悬停进入时激活特效（行：435-442）
```csharp
if (this.m_entity.HasHealingDoesDamageHint())
{
    Spell actorSpell6 = this.GetActorSpell(SpellType.HEALING_DOES_DAMAGE_HINT_BURST, true);
    if (actorSpell6 != null)
    {
        actorSpell6.Reactivate();
    }
    ZoneMgr.Get().OnHealingDoesDamageEntityMousedOver();
}
```

### Card.cs — 鼠标悬停退出时清理（行：569-572）
```csharp
if (this.m_entity.HasHealingDoesDamageHint())
{
    ZoneMgr.Get().OnHealingDoesDamageEntityMousedOut();
}
```

### Card.cs — 随从入场时通知（行：9227-9230）
```csharp
if (this.m_entity.HasHealingDoesDamageHint())
{
    ZoneMgr.Get().OnHealingDoesDamageEntityEnteredPlay();
}
```

### Entity.cs — tag 实时变更响应（行：125-126）
```csharp
public virtual void OnRealTimeTagChanged(Network.HistTagChange change)
{
    GAME_TAG tag = (GAME_TAG)change.Tag;
    if (tag <= GAME_TAG.HEALING_DOES_DAMAGE_HINT)
    {
        // ... 级联分支处理，与 DIVINE_SHIELD、ZONE_POSITION 等在同一判断链中
    }
}
```
tag 变化时实时触发 Entity 的变更处理。此 tag 在级联判断链的上层分支中。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LIFESTEAL_DOES_DAMAGE_HINT | — | 同功能类型：吸血转伤害的视觉提示（Card.cs 中相邻处理） |
| SPELLPOWER_DOUBLE | 356 | 同模式：Card.cs 中 HasSpellPower() 和 HasHealingDoesDamageHint() 在相同的鼠标悬停/入场流程中并列检查 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常治疗——无特殊视觉提示 |
| 1 | 治疗转伤害提示——手牌中卡牌显示红色警示特效 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | LIFESTEAL_DOES_DAMAGE_HINT 的 tag ID | 搜索按 tag 名在 GAME_TAG.cs 中未找到 LIFESTEAL_DOES_DAMAGE_HINT 枚举项 | Card.cs 中 HasLifestealDoesDamageHint() 与 HasHealingDoesDamageHint() 并列使用 |
| 2 | 服务端在何种光环/条件下设置此 tag | 无服务端代码 | 通常与"奥金尼灵魂祭司"类效果关联——使治疗转为伤害的持续光环 |
| 3 | HEALING_DOES_DAMAGE_HINT_BURST 和 IDLE 两个 Spell 的具体视觉差异 | 客户端特效资源 | BURST 通常是入场/激活时的爆发特效，IDLE 是持续显示的特效 |
