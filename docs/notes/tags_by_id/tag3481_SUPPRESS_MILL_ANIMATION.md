# SUPPRESS_MILL_ANIMATION (3481)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

SUPPRESS_MILL_ANIMATION 控制卡牌"烧毁"（mill，即抽牌时牌库空导致的疲劳/爆牌）动画的显示。当实体或其实体的控制者 Player 拥有此 tag 时，该卡牌被 mill 时跳过动画直接隐藏。这是对 mill 动画的全局/单卡级别的静默开关。

在 `Card.MillCard()` 中，此 tag 与 `IGNORE_SUPPRESS_MILL_ANIMATION` 组成双重检查：
1. 先检查实体是否标记了"忽略抑制"（IGNORE_SUPPRESS_MILL_ANIMATION）——如果有，正常播放 mill 动画
2. 否则，检查实体或其控制者是否有 SUPPRESS_MILL_ANIMATION——如果有，跳过动画，直接隐藏卡牌

这种设计允许在大部分卡牌抑制 mill 动画的同时，对特定卡牌（标记了 IGNORE_SUPPRESS_MILL_ANIMATION）保留动画播放。

写入方未在客户端代码中——此 tag 由服务端在特定对局状态（如 Battlegrounds 战斗阶段）或通过卡牌效果设置。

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
Mill 动画的启用/抑制逻辑。三层检查：`m_skipMilling` 本地标记（最优先）→ 抑制/反抑制组合检查 → 正常播放 mill 动画协程。SUPPRESS_MILL_ANIMATION 检查范围包括实体自身和控制者 Player，即可以按卡牌或按玩家维度抑制。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IGNORE_SUPPRESS_MILL_ANIMATION | 3482 | 覆盖 SUPPRESS_MILL_ANIMATION——标记此 tag 的卡牌即使有抑制也正常播放 mill 动画 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常播放 mill 动画 |
| 1 | 抑制 mill 动画（卡牌直接隐藏） |

dbf 无记录——纯运行时 tag，由服务端或卡牌效果在特定阶段设置。
