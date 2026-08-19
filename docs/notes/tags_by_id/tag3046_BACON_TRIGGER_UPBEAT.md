# BACON_TRIGGER_UPBEAT (3046)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 53 records (CARD_TAG 53) | `_query_card_tag.py` → 53 cards
> 🔵 客户端可验证

## 机制

BACON_TRIGGER_UPBEAT 控制酒馆战棋中拥有"UPBEAT"类触发效果的随从的触发动画类型。在 `Entity.GetTriggerSpellType()` 方法中，通过 HasTag 检查决定返回哪个触发特效。

判断逻辑（行 3583-3601）：在酒馆战棋对局中，按优先级依次检查多个触发类型标记——`BACON_TRIGGER_XY_STAY`（最高优先级）→ `BACON_TRIGGER_XY` → `BACON_TRIGGER_UPBEAT` → 快速触发 → 默认 TRIGGER。拥有 BACON_TRIGGER_UPBEAT tag 的随从返回 `SpellType.TRIGGER_UPBEAT`，播放专门设计的 UPBEAT 触发视觉特效（区别于普通的 TRIGGER 特效）。

该 tag 的值来自 dbf 卡牌静态配置，53 张卡牌拥有此 tag，值均为 1（布尔为真）。对局中不变化。

### 值的来源

dbf 静态配置（CARD_TAG 表）。53 张卡牌预设为 1，非运行时计算。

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

消费代码：采用优先级链式 HasTag 检查——XY_STAY > XY > UPBEAT > FAST > 默认 TRIGGER。BACON_TRIGGER_UPBEAT 作为第三优先级，为 UPBEAT 类随从提供独特的触发动画。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TRIGGER_XY | 3047 | 同代码块内优先级链——优先级高于 UPBEAT，是另一种酒馆战棋触发动画类型。GAME_TAG.cs 中紧接 `BACON_TRIGGER_UPBEAT = 3046` 之后自动递增 |
| BACON_TRIGGER_XY_STAY | 3932 | 同代码块内——最高优先级的酒馆战棋触发动画类型（持续显示的触发特效） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 使用 UPBEAT 触发动画（SpellType.TRIGGER_UPBEAT） |
| 0 / 无此 tag | 走后续优先级检查或默认 TRIGGER 动画 |

## dbf

53 条记录，全部来自 CARD_TAG，值均为 1。卡牌预设此 tag 后，触发效果播放时使用 UPBEAT 专属动画。
