# BACON_PLAYER_RESULTS_HERO_OVERRIDE (1649)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 13 records (CARD_TAG.json) | `_query_card_tag.py` → 13 cards

## 机制

强制酒馆战棋结算界面中的英雄卡牌使用酒馆战棋英雄专属的 Actor 预制体（prefab），而非默认的英雄外观。

`ActorNames.cs` 的 `GetActorPath()` 方法在决定英雄卡牌的 Actor 路径时检查此 tag。当实体类型为 HERO 且拥有此 tag（或 BACON_IS_KEL_THUZAD）时，无论该英雄的实际 HeroType 是什么，都返回酒馆战棋英雄专用的 Actor 路径 `Card_Play_Bacon_Hero.prefab`。正常流程中，酒馆战棋英雄通过 `GameUtils.GetHeroType()` 返回的 `BATTLEGROUNDS_HERO` 类型也会走此路径，但此 tag 为那些 heroType 判定不覆盖的特殊英雄提供了绕过机制。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 13 条记录，值均为 entity ID（61910 和 79618 两个不同值）。写入方未在客户端代码中。

### 生命周期

卡牌加载时由服务端设置，对局中不变。客户端在渲染英雄 Actor 时读取。

## 代码引用

### ActorNames.cs — `GetActorPath()`（行：442-462）

```csharp
TAG_CARDTYPE cardType = entityBase.GetCardType();
switch (cardType)
{
case TAG_CARDTYPE.HERO:
{
    if (entityBase.HasTag(GAME_TAG.BACON_IS_KEL_THUZAD)
        || entityBase.HasTag(GAME_TAG.BACON_PLAYER_RESULTS_HERO_OVERRIDE))
    {
        return "Card_Play_Bacon_Hero.prefab:227eb40f91281fa429c48c8a730c982f";
    }
    CardHero.HeroType? heroType = GameUtils.GetHeroType(entityBase.GetCardId());
    if (heroType != null)
    {
        CardHero.HeroType valueOrDefault = heroType.GetValueOrDefault();
        if (valueOrDefault == CardHero.HeroType.BATTLEGROUNDS_HERO)
        {
            return "Card_Play_Bacon_Hero.prefab:227eb40f91281fa429c48c8a730c982f";
        }
        // ...
    }
}
```

有 BACON_PLAYER_RESULTS_HERO_OVERRIDE 或 BACON_IS_KEL_THUZAD 的英雄直接使用酒馆战棋英雄 Actor，绕过 heroType 判定。

### GAME_TAG.cs — 枚举定义（行：461）

```csharp
BACON_PLAYER_RESULTS_HERO_OVERRIDE = 1649,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_IS_KEL_THUZAD | 1598 | 同条件分支——有任一 tag 即使用酒馆战棋英雄 Actor |

## 值语义

**类型**：数值（推测为 entity ID）

| 值 | 含义 |
|----|------|
| 61910 / 79618 | 设置为该值即触发 Actor 覆盖——具体数值含义未在客户端代码中暴露 |
| 0 / 未设置 | 正常按 heroType 判定 Actor 路径 |

13 条 CARD_TAG 记录分布在两个不同数值（61910: 8 条, 79618: 5 条）。
