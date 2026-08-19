# AFFECTED_BY_HEALING_DOES_DAMAGE (1118)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 17 records (CARD_TAG.json) | `_query_card_tag.py` → 17 cards

## 机制

AFFECTED_BY_HEALING_DOES_DAMAGE 标记一个实体受"治疗转伤害"效果影响。当此 tag 存在时，客户端在判断是否显示"治疗转伤害提示"（Healing Does Damage Hint）时将其视为条件之一。

客户端消费代码在 `Card.CanPlayHealingDoesDamageHint()` 方法中。该方法检查三个条件（任一满足即可）来决定是否显示治疗转伤害提示：
1. 实体拥有 `AFFECTED_BY_HEALING_DOES_DAMAGE`
2. 实体拥有 `LIFESTEAL`
3. 实体的卡牌文本中包含治疗加成 token

这三个条件覆盖了治疗转伤害的不同触发源头——AFFECTED_BY_HEALING_DOES_DAMAGE 是其中"被外部效果标记"的路径，LIFESTEAL 是吸血关键词自身，治疗加成 token 是卡牌文本内置的。

CARD_TAG 中有 17 条记录，全部值为 1。写入方未在客户端代码中找到——推测由服务端 power 脚本或 aura 动态设置。

### 值的来源

服务端通过 dbf 卡牌配置下发（CARD_TAG 17 条记录）或运行时由服务端动态设置（作为 power 效果的结果）。

### 生命周期

对局中由服务端控制。可能是静态配置（dbf 中的卡牌天生拥有），也可能是运行时效果临时赋予。客户端只读取。

## 代码引用

### Card.cs — `CanPlayHealingDoesDamageHint()`（行：1296-1298）
```csharp
public bool CanPlayHealingDoesDamageHint()
{
    return this.IsShown() 
        && this.m_entity != null 
        && !(this.m_actor == null) 
        && this.m_actor.IsShown() 
        && (this.m_entity.HasTag(GAME_TAG.AFFECTED_BY_HEALING_DOES_DAMAGE) 
            || this.m_entity.HasTag(GAME_TAG.LIFESTEAL) 
            || this.m_entity.GetCardTextBuilder().ContainsBonusHealingToken(this.m_entity));
}
```
AFFECTED_BY_HEALING_DOES_DAMAGE 是触发治疗转伤害提示的三个条件之一。该方法在卡牌和 Actor 都可见时才生效。当任一条件满足时，客户端会播放"治疗转伤害"的视觉提示（hint）。

### GAME_TAG.cs — 枚举定义
```csharp
AFFECTED_BY_HEALING_DOES_DAMAGE = 1118,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LIFESTEAL | — | 同条件：在 `CanPlayHealingDoesDamageHint()` 中与 AFFECTED_BY_HEALING_DOES_DAMAGE 以 OR 并列，吸血关键词是治疗转伤害的内置来源 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 不受影响——不触发治疗转伤害提示 |
| 1 | 受影响——满足治疗转伤害提示的条件之一 |
