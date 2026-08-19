# NOZDORMU_DORMANT_EFFECT_WATCHER (4410)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: HasTag, 2 files, 2 call sites | depth: standard
> `_classify.py` → dbf: 1 records (CARD_TAG) | card_tag: 1 cards
> dbf_richness: normal

## 机制

此 tag 标记一个实体为"诺兹多姆休眠效果监视者"（Nozdormu Dormant Effect Watcher）。与 `NOZDORMU_DORMANT_EFFECT_HELPER` 配对使用，共同驱动诺兹多姆相关卡牌的休眠交互视觉特效。

当带此 tag 的实体被鼠标悬停时（ZonePlay.OnNozdormuHelperEntityMousedOver），游戏遍历战场上所有带 `NOZDORMU_DORMANT_EFFECT_WATCHER` tag 的卡牌，对每张激活 `SpellType.NOZDORMU_HELPER` 法术的 BIRTH 状态。这产生了"Helper 被悬停时，Watcher 卡牌发光/高亮"的交互效果。

Watcher 和 Helper 的角色区分：Helper 是触发方（被悬停的实体），Watcher 是响应方（被高亮的实体）——与 ZoneHand 中的触发方向相反（手牌中是 Watcher 触发、Helper 响应）。

### 值的来源

dbf 中 1 条 CARD_TAG 记录——静态配置。也可能由服务端运行时设置。

### 生命周期

卡牌加载时从 dbf 读取或运行时由服务端设置。客户端在悬停事件时读取。

## 代码引用

### EntityBase.cs — `IsNozdormuDormantEffectWatcher()`（行 788）

```csharp
public bool IsNozdormuDormantEffectWatcher()
{
    return this.HasTag(GAME_TAG.NOZDORMU_DORMANT_EFFECT_WATCHER);
}
```

便捷查询方法。

### ZonePlay.cs — `OnNozdormuHelperEntityMousedOver()`（行 679）

```csharp
public override void OnNozdormuHelperEntityMousedOver()
{
    if (TargetReticleManager.Get().IsActive())
    {
        return;
    }
    foreach (Card card in this.m_cards)
    {
        Entity entity = card.GetEntity();
        if (entity != null && entity.HasTag(GAME_TAG.NOZDORMU_DORMANT_EFFECT_WATCHER))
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

Helper 被悬停时，遍历战场上所有 Watcher，对每个激活 NOZDORMU_HELPER 视觉效果。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NOZDORMU_DORMANT_EFFECT_HELPER | 4409 | 配对使用——Helper 触发悬停事件，Watcher 响应视觉效果 |
| NOZDORMU_HINT | 4406 | 同一诺兹多姆效果体系 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不做 Watcher 响应 |
| 1 | 当 Helper 被悬停时显示 NOZDORMU_HELPER 法术效果 |
