# IGNORE_SUPPRESS_MILL_ANIMATION (3482)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

IGNORE_SUPPRESS_MILL_ANIMATION 是 SUPPRESS_MILL_ANIMATION 的覆盖标记。当全局或玩家级 mill 动画抑制激活时，拥有此 tag 的卡牌仍然正常播放 mill（烧毁/爆牌）动画。这是一个"白名单"机制——在整体抑制 mill 动画的对局阶段中，为特定卡牌保留动画表现。

在 `Card.MillCard()` 中，检查顺序为：先检查实体是否没有 IGNORE_SUPPRESS_MILL_ANIMATION，在此基础上再检查是否有 SUPPRESS_MILL_ANIMATION。因此 IGNORE 标记优先级最高——只要实体有此 tag，无论自己或控制者是否有 SUPPRESS，mill 动画都会正常播放。

dbf 中有 2 张卡牌设置了此 tag（均为 tagValue=1），表明这是对特定卡牌的手动配置。从命名和值分布看，此 tag 应为布尔类型，值为 1 时生效。

## 代码引用

### Card.cs — `MillCard()`（行：8949-8965）
```csharp
private void MillCard()
{
    if (this.m_skipMilling)
    {
        this.m_actor.Hide();
        return;
    }
    if (!this.m_entity.HasTag(GAME_TAG.IGNORE_SUPPRESS_MILL_ANIMATION) && (this.m_entity.HasTag(GAME_TAG.SUPPRESS_MILL_ANIMATION) || this.m_entity.GetController().HasTag(GAME_TAG.SUPPRESS_MILL_ANIMATION)))
    {
        this.m_actor.Hide();
        return;
    }
    if (this.m_entity != null)
    {
        this.m_beingDrawnByOpponent = this.m_entity.GetController().IsOpposingSide();
    }
    base.StartCoroutine(this.MillCardWithTiming());
}
```
Mill 动画的三层检查逻辑。`!HasTag(IGNORE_SUPPRESS_MILL_ANIMATION)` 作为抑制检查的前置条件——标记此 tag 的实体直接跳过后续的 SUPPRESS 检查，进入正常 mill 动画流程。这是优先级最高的判断：IGNORE > SUPPRESS > 默认播放。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | 两张卡牌（cardId: 100963, 102903），tagValue=1，isReferenceTag=0 |

此 tag 的 dbf 记录极少（仅 2 张卡牌），说明这是针对特定卡牌的特殊配置——在全局 mill 动画被抑制的场景中，这两张卡牌仍然展示 mill 动画。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SUPPRESS_MILL_ANIMATION | 3481 | 被 IGNORE_SUPPRESS_MILL_ANIMATION 覆盖——IGNORE 存在时 SUPPRESS 失效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不覆盖抑制——正常遵循 SUPPRESS_MILL_ANIMATION 规则 |
| 1 | 忽略 mill 动画抑制——始终正常播放 mill 动画 |

2 张卡牌通过 dbf（CARD_TAG）静态配置为 1，其余卡牌无此 tag（等效于 0）。
