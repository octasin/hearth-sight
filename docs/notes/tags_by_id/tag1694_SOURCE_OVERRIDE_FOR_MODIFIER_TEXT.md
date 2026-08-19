# SOURCE_OVERRIDE_FOR_MODIFIER_TEXT (1694)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag, HasTag）

## 机制

此 tag 用于覆盖伤害/治疗加成计算中的 **controller 来源**。在计算法术伤害（Spellpower）或治疗加成时，系统需要确定"谁的"法强生效。默认情况下，加成来自当前实体所在的 controller，但此 tag 允许将 controller 重定向到另一个实体。

在 `Entity.GetControllerForDamageOrHealingBonus()` 方法中，如果实体有此 tag，则其值被读取为一个实体 ID，通过 `GameState.Get().GetEntity(tagValue)` 解析出目标实体，再获取该实体的 controller。所得到的 controller 的法术伤害/治疗加成相关 tag 值将被用于当前实体的伤害/治疗计算。

此 tag 的"FOR_MODIFIER_TEXT"名称暗示其与卡牌文本中的数值渲染有关——推测是为了让卡牌描述（如"造成 $2 点伤害"）中的加粗数值能正确反映法强加成后的结果。但从客户端代码来看，`GetControllerForDamageOrHealingBonus()` 方法返回的 controller 统一用于后续计算，调用方在代码引用范围内未区分"文本渲染"和"实际伤害计算"路径——因此无法确认此 tag 是否仅影响视觉显示或同时也影响实际伤害数值。两者的分离在客户端代码中不可得。

值的来源：index 显示 HasTag + GetTag 两种引用类型，但无 SetTag 引用。dbf 中无记录。推测此 tag 由服务端在运行时根据卡牌效果设置，值指向某个特定实体。客户端只读取，不写入。

## 代码引用

### Entity.cs — `GetControllerForDamageOrHealingBonus()`（行：2656-2658）

```csharp
if (base.HasTag(GAME_TAG.SOURCE_OVERRIDE_FOR_MODIFIER_TEXT))
{
    return GameState.Get().GetEntity(base.GetTag(GAME_TAG.SOURCE_OVERRIDE_FOR_MODIFIER_TEXT)).GetController();
}
if (base.IsLettuceAbility())
{
    global::Entity lettuceAbilityOwner = this.GetLettuceAbilityOwner();
    if (lettuceAbilityOwner != null)
    {
        return lettuceAbilityOwner.GetController();
    }
}
global::Entity parentEntity = this.GetParentEntity();
if (parentEntity != null && parentEntity.IsLettuceAbility())
{
```

HasTag 检查后，通过 GetTag 读取 tag 值作为实体 ID，解析出实体后获取其 controller。这是此方法中优先级最高的分支——在此 tag 存在时直接返回覆盖的 controller，跳过佣兵技能拥有者（lettuce ability owner）和父实体的 fallback 逻辑。后续的佣兵相关 fallback 表明此方法在使用佣兵战棋的环境中也有意义。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| 无明确关联 tag | — | 此 tag 独立工作，在 `GetControllerForDamageOrHealingBonus()` 中作为最高优先级分支 |

## 值语义

**类型**：引用（实体 ID）

| 值 | 含义 |
|----|------|
| 0（无此 tag） | 使用默认 controller 来源（自身 controller 或佣兵技能拥有者等 fallback） |
| > 0 | 值是一个实体 ID，用于定位覆盖的 controller 来源 |

dbf 无记录。此 tag 为纯运行时引用，推测值由服务端在实体上动态设置。
