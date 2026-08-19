# DEATH_SPELL_OVERRIDE (2722)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

DEATH_SPELL_OVERRIDE 覆盖英雄的死亡特效动画。当 player entity 上有此 tag 时，英雄死亡时使用 tag 值对应的死亡特效（`DeathSpellType`），而非默认的死亡特效。

客户端在两处消费此 tag：

1. **Card.IsHeroUsingDeathSpellOverride()**：判断当前卡牌（英雄）是否应使用覆盖的死亡特效。条件：实体是英雄 + controller 的 DEATH_SPELL_OVERRIDE tag 值非 0
2. **GameEntity**：在英雄死亡特效激活时，从 controller 读取此 tag 的值，强转为 `DeathSpellType` 枚举后通过 `DeathSpellConfig.Get().GetSpell()` 获取对应的特效 Spell 实例并播放

核心逻辑：tag 值 = `DeathSpellType` 枚举值 → 查找对应死亡特效 Spell → 播放。

dbf 无记录（纯运行时 tag）。写入方推测在服务端动态设置。

## 代码引用

### Card.cs — IsHeroUsingDeathSpellOverride（行: 2092-2096）

```csharp
private bool IsHeroUsingDeathSpellOverride()
{
    global::Entity entity = this.GetEntity();
    return entity != null && entity.GetCardType() == TAG_CARDTYPE.HERO 
        && entity.GetController().GetTag(GAME_TAG.DEATH_SPELL_OVERRIDE) != 0;
}
```

判断英雄是否使用覆盖死亡特效——从 controller（player entity）读取 tag 值。

### GameEntity.cs — 死亡特效激活（行: 1781-1785）

```csharp
Player controller = card.GetController();
DeathSpellType tag = (DeathSpellType)controller.GetTag(GAME_TAG.DEATH_SPELL_OVERRIDE);
Spell spell = DeathSpellConfig.Get().GetSpell(tag);
if (spell != null)
{
    spell.SetSource(card.gameObject);
```

将 tag 值强转为 `DeathSpellType` 枚举后获取对应特效并设置源卡牌。

### GAME_TAG.cs — 枚举定义（行: 1973）

```csharp
LETTUCE_FACTION = 2720,
DEATH_SPELL_OVERRIDE = 2722,
```

## dbf 数据

无 dbf 记录——纯运行时 tag。

## 关联 tag

无明确关联 tag — 此 tag 独立控制英雄死亡特效覆盖。

## 值语义

- 类型：DeathSpellType 枚举
- 值 = 0：使用默认死亡特效
- 值 = N (N > 0)：使用 DeathSpellConfig 中对应类型的死亡特效
- 写入方推测在服务端动态设置，客户端只读
