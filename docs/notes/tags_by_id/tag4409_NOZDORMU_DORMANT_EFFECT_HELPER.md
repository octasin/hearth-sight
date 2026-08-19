# NOZDORMU_DORMANT_EFFECT_HELPER (4409)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: HasTag, 2 files, 2 call sites | depth: standard
> `_classify.py` → dbf: 0 records () | card_tag: 0 cards
> dbf_richness: sparse — dbf 无记录，纯运行时 tag

## 机制

此 tag 标记一个实体为"诺兹多姆休眠效果助手"（Nozdormu Dormant Effect Helper）。与 `NOZDORMU_DORMANT_EFFECT_WATCHER` 配对使用，共同驱动诺兹多姆相关卡牌的休眠交互视觉特效。

当 Watcher 实体被鼠标悬停时（ZoneHand.OnNozdormuWatcherEntityMousedOver），游戏遍历手牌中所有带 `NOZDORMU_DORMANT_EFFECT_HELPER` tag 的卡牌，对每张激活 `SpellType.NOZDORMU_HELPER` 法术的 BIRTH 状态。这产生了"监视者悬停时，助手卡牌发光/高亮"的交互效果。

Watcher 和 Helper 的角色区分：Watcher 是触发方（被悬停的实体），Helper 是响应方（被高亮的实体）。两者都通过 `EntityBase` 上的便捷方法查询。

### 值的来源

运行时由服务端根据卡牌效果设置——将某些实体标记为 Helper 角色。

### 生命周期

服务端在实体进入相关区域时设置。客户端在悬停事件时读取。

## 代码引用

### EntityBase.cs — `IsNozdormuDormantEffectHelper()`（行 794）

```csharp
public bool IsNozdormuDormantEffectHelper()
{
    return this.HasTag(GAME_TAG.NOZDORMU_DORMANT_EFFECT_HELPER);
}
```

便捷查询方法，封装对 tag 的检查。

### ZoneHand.cs — `OnNozdormuWatcherEntityMousedOver()`（行 163）

```csharp
public override void OnNozdormuWatcherEntityMousedOver()
{
    if (TargetReticleManager.Get().IsActive())
    {
        return;
    }
    foreach (Card card in this.m_cards)
    {
        Entity entity = card.GetEntity();
        if (entity != null && entity.HasTag(GAME_TAG.NOZDORMU_DORMANT_EFFECT_HELPER))
        {
            Spell actorSpell = card.GetActorSpell(SpellType.NOZDORMU_HELPER, true);
            if (actorSpell != null)
            {
                actorSpell.ActivateState(SpellStateType.BIRTH);
            }
        }
    }
}
```

Watcher 被悬停时，遍历手牌中所有 Helper，对每个激活 NOZDORMU_HELPER 视觉效果。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NOZDORMU_DORMANT_EFFECT_WATCHER | 4410 | 配对使用——Watcher 触发悬停事件，Helper 响应视觉效果 |
| NOZDORMU_HINT | 4406 | 同一诺兹多姆效果体系 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不做 Helper 响应 |
| 1 | 当 Watcher 被悬停时显示 NOZDORMU_HELPER 法术效果 |
