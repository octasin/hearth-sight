# BACON_TRIGGER_XY (3047)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 132 records (CARD_TAG 132) | `_query_card_tag.py` → 132 cards
> 🔵 客户端可验证

## 机制

BACON_TRIGGER_XY 控制酒馆战棋中拥有"XY"类触发效果的随从的触发动画类型。在 `Entity.GetTriggerSpellType()` 方法中，通过 HasTag 检查决定返回哪个触发特效。

判断逻辑（行 3589）：在酒馆战棋对局中，`BACON_TRIGGER_XY_STAY` 优先级最高，其次是 BACON_TRIGGER_XY（第二级），然后是 `BACON_TRIGGER_UPBEAT`（第三级）。拥有 BACON_TRIGGER_XY tag 的随从返回 `SpellType.TRIGGER_XY`，播放 XY 式触发视觉特效。

该 tag 是酒馆战棋触发动画分类系统中的一级——不同于 UPBEAT（第三级）和 XY_STAY（最高级，持续显示），TRIGGER_XY 是标准的 XY 触发动画。

该 tag 的值来自 dbf 卡牌静态配置，132 张卡牌拥有此 tag，值均为 1（布尔为真）。是三种酒馆战棋触发 tag 中卡牌数最多的一个（BACON_TRIGGER_UPBEAT 53 张，BACON_TRIGGER_XY_STAY 2 张，BACON_TRIGGER_XY 132 张）。

### 值的来源

dbf 静态配置（CARD_TAG 表）。132 张卡牌预设为 1，非运行时计算。

### 生命周期

对局开始时随卡牌定义加载。在每次触发效果播放前被 `GetTriggerSpellType()` 读取以决定动画类型。写入方未在客户端代码中，推测对局中值不变。

## 代码引用

### Entity.cs — `GetTriggerSpellType()`（行：3583-3601）

```csharp
if (gameMgr != null && gameMgr.IsBattlegrounds() && gameState != null)
{
    if (base.HasTag(GAME_TAG.BACON_TRIGGER_XY_STAY))
    {
        return SpellType.TRIGGER_XY_STAY;
    }
    if (base.HasTag(GAME_TAG.BACON_TRIGGER_XY))
    {
        return SpellType.TRIGGER_XY;
    }
    if (base.HasTag(GAME_TAG.BACON_TRIGGER_UPBEAT))
    {
        return SpellType.TRIGGER_UPBEAT;
    }
    if (gameState.IsUsingFastActorTriggers() && !base.IsHeroPower())
    {
        return SpellType.FAST_TRIGGER;
    }
}
return SpellType.TRIGGER;
```

消费代码：BACON_TRIGGER_XY 是优先级链的第二级。在 GAME_TAG.cs 中，`BACON_TRIGGER_XY` 位于行 1829，紧接 `BACON_TRIGGER_UPBEAT = 3046`（行 1827）之后无显式赋值，自动递增为 3047。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TRIGGER_UPBEAT | 3046 | 同代码块内优先级链——优先级低于 XY，是另一种酒馆战棋触发动画类型 |
| BACON_TRIGGER_XY_STAY | 3932 | 同代码块内——最高优先级（持续显示的触发特效），XY 在它之后检查 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 使用 XY 触发动画（SpellType.TRIGGER_XY） |
| 0 / 无此 tag | 走后续优先级检查或默认 TRIGGER 动画 |

## dbf

132 条记录，全部来自 CARD_TAG，值均为 1。卡牌预设此 tag 后，触发效果播放时使用 XY 专属动画。
