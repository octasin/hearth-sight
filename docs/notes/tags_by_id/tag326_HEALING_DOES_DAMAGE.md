# HEALING_DOES_DAMAGE (326)

> **Tier 1** 🔵 (客户端可验证) | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` -> 1 record (CARD_TAG) | `_query_card_tag.py` -> 1 card

## 机制

HEALING_DOES_DAMAGE 是一个控制器级别的效果 tag，标记拥有者的治疗效果会转而造成伤害。客户端中仅用于视觉提示——在玩家手牌区域中，当持有者有此 tag 且手中卡牌可触发该提示时，显示 `HEALING_DOES_DAMAGE_HINT_BURST` 法术特效。

dbf 中有 1 条 CARD_TAG 记录（cardId=113124，值=1），表明有一张卡牌通过 dbf 静态携带此 tag。推测实际的游戏逻辑（治疗效果转伤害）由服务端处理，客户端仅负责 UI 提示。

### 值的来源

1 张卡牌通过 dbf CARD_TAG 静态设置为 1（非 isReferenceTag）。对局中可能由卡牌效果动态赋予，但客户端代码中仅读取 HasTag，不涉及写入。

### 生命周期

推测在对局开始时从 dbf 加载，后续可能由卡牌效果动态赋予（如牧师暗影形态类效果）。客户端不管理生命周期。

## 代码引用

### ZoneHand.cs — 手牌法术特效提示（行：1303-1310）

```csharp
if ((controller.HasTag(GAME_TAG.HEALING_DOES_DAMAGE) && card.CanPlayHealingDoesDamageHint()) || (controller.HasTag(GAME_TAG.LIFESTEAL_DAMAGES_OPPOSING_HERO) && card.CanPlayLifestealDoesDamageHint()))
{
    Spell actorSpell = card.GetActorSpell(SpellType.HEALING_DOES_DAMAGE_HINT_BURST, true);
    if (actorSpell != null)
    {
        actorSpell.Reactivate();
    }
}
```

当持有者具有 HEALING_DOES_DAMAGE 且手牌中的卡牌可触发该提示时，在手牌区域显示 HEALING_DOES_DAMAGE_HINT_BURST 法术特效——视觉效果提示玩家"你的治疗效果将造成伤害"。

### GAME_TAG.cs — 枚举定义

```csharp
HEALING_DOES_DAMAGE = 326,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | cardId=113124, value=1, isReferenceTag=0 |

仅 1 张卡牌静态携带此 tag。非 isReferenceTag（值为硬数据而非引用标记）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LIFESTEAL_DAMAGES_OPPOSING_HERO | 2029 | 同一代码块中的并行条件——吸血效果转而伤害敌方英雄的类似效果 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 治疗效果正常工作 |
| 1 | 治疗效果转为造成伤害 |

dbf 唯一记录的值为 1，代码中检查 `HasTag(HEALING_DOES_DAMAGE)` 为布尔语义。
