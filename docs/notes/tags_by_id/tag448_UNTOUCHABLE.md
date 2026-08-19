# UNTOUCHABLE (448)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 6 files, 11 call sites
> `_query_dbf_tag.py` → 120 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 120 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

UNTOUCHABLE 是一个复合状态效果 tag，赋予实体全面的交互免疫。从客户端代码来看，它产生了三个层面的效果：

### 1. 免疫法术和英雄技能指向

`EntityBase.CanBeTargetedBySpells()` 和 `CanBeTargetedByHeroPowers()` 中都直接检查 UNTOUCHABLE：具有此 tag 的实体无法被法术或英雄技能选为目标。这与 CANT_BE_TARGETED_BY_SPELLS / CANT_BE_TARGETED_BY_HERO_POWERS 平行运作，形成双重保护。

### 2. 视为免疫

`EntityBase.IsImmune()` 将 UNTOUCHABLE 与 IMMUNE tag 并列：`HasTag(IMMUNE) || HasTag(UNTOUCHABLE)`。这意味着具有 UNTOUCHABLE 的实体在客户端通过 `IsImmune()` 检查（推测因此获得免疫的视觉效果和不受伤害的 UI 表现，但具体的免疫视觉渲染路径需查 `IsImmune()` 的调用方才可确认）。

### 3. 排除于多种交互之外

- **磁力链接**（ZonePlay.cs 三处 + ZoneMgr.cs）：UNTOUCHABLE 实体不能作为磁力随从的融合目标——在磁力放置位置预测、磁力链接特效激活、磁力放下回调中全部排除。
- **战场随从计数**（GameState.cs）：在遍历战场区统计随从数量时，默认排除 UNTOUCHABLE 实体（除非显式传入 `includeUntouchables` 参数）。
- **随从休眠判定**（EntityBase.IsAsleep）：UNTOUCHABLE 实体不被视为"休眠"状态——即使满足休眠的其他条件也会被排除。
- **佣兵任务弱点特效**（LettuceMissionEntity.cs）：弱点溅射特效不会在 UNTOUCHABLE 实体上显示。
- **英雄皮肤视觉**（Hero_06ah_EyeScalar.cs）：UNTOUCHABLE 作为有效状态效果之一，触发特定英雄皮肤的视觉特效动画。

写入方未在客户端代码中。dbf 中有 120 条 CARD_TAG 记录（全部值 = 1），分布在 120 张卡牌上，全部非 isReferenceTag——说明这些卡牌自身具有 UNTOUCHABLE 属性（而非引用型关键词）。

## 代码引用

### EntityBase.cs — 免疫指向和保护

**`CanBeTargetedBySpells()`（行 200-203）：**
```csharp
public bool CanBeTargetedBySpells()
{
    return !this.HasTag(GAME_TAG.CANT_BE_TARGETED_BY_SPELLS) && !this.HasTag(GAME_TAG.UNTOUCHABLE);
}
```

**`CanBeTargetedByHeroPowers()`（行 206-209）：**
```csharp
public bool CanBeTargetedByHeroPowers()
{
    return !this.HasTag(GAME_TAG.CANT_BE_TARGETED_BY_HERO_POWERS) && !this.HasTag(GAME_TAG.UNTOUCHABLE);
}
```

**`IsImmune()`（行 266-269）：**
```csharp
public bool IsImmune()
{
    return this.HasTag(GAME_TAG.IMMUNE) || this.HasTag(GAME_TAG.UNTOUCHABLE);
}
```

**`IsAsleep()`（行 326-329）：**
```csharp
public bool IsAsleep()
{
    return this.HasTag(GAME_TAG.SHOW_SLEEP_ZZZ_OVERRIDE) || (this.GetNumTurnsInPlay() == 0
        && this.GetNumAttacksThisTurn() == 0 && !this.HasCharge() && !this.HasTag(GAME_TAG.NON_KEYWORD_CHARGE)
        && !this.HasRush() && !this.ReferencesAutoAttack() && !this.HasTag(GAME_TAG.UNTOUCHABLE)
        && !this.IsLocation() && ... && !this.IsTitan());
}
```

### ZonePlay.cs — 磁力链接排除

**磁力放置链接特效（行 155）：**
```csharp
if (entity.HasTag(GAME_TAG.UNTOUCHABLE) || !entity.CanBeMagnitizedBy(heldCard.GetEntity())
    || entity.GetRealTimeZone() != TAG_ZONE.PLAY)
{
    SpellUtils.ActivateDeathIfNecessary(card2.GetActorSpell(SpellType.MAGNETIC_PLAY_LINKED_LEFT, true));
    SpellUtils.ActivateDeathIfNecessary(card2.GetActorSpell(SpellType.MAGNETIC_PLAY_UNLINKED_LEFT, true));
    SpellUtils.ActivateDeathIfNecessary(card2.GetActorSpell(SpellType.MAGNETIC_PLAY_UNLINKED_LEFT_DIMMED, true));
}
```

**磁力链接目标查找（行 236）：**
```csharp
if (!entity.HasTag(GAME_TAG.UNTOUCHABLE) && entity.CanBeMagnitizedBy(playedCard.GetEntity())
    && entity.GetRealTimeZone() == TAG_ZONE.PLAY)
```

**磁力放下回调（行 303）：**
```csharp
if (!entity.HasTag(GAME_TAG.UNTOUCHABLE) && entity.CanBeMagnitizedBy(droppedCard.GetEntity()))
```

### ZoneMgr.cs — 磁力位置预测（行 2437）

```csharp
if (entityAtSlot != null && entityAtSlot.CanBeMagnitizedBy(entity) && !entityAtSlot.IsDormant()
    && !entityAtSlot.HasTag(GAME_TAG.UNTOUCHABLE))
```

### GameState.cs — 战场计数排除（行 557）

```csharp
if (entity.GetController() == player && entity.IsMinion()
    && (includeUntouchables || !entity.HasTag(GAME_TAG.UNTOUCHABLE)))
{
    num++;
}
```

### Hero_06ah_EyeScalar.cs — 英雄皮肤视觉（行 82）

```csharp
return this.m_heroEntity != null && (... || this.m_heroEntity.HasTag(GAME_TAG.HEAVILY_ARMORED)
    || this.m_heroEntity.HasTag(GAME_TAG.UNTOUCHABLE));
```

### LettuceMissionEntity.cs — 佣兵任务弱点特效（行 1356）

```csharp
if (flag && !card.GetEntity().IsDormant() && !card.GetEntity().HasTag(GAME_TAG.UNTOUCHABLE))
{
    card.ShowWeaknessSplat();
}
```

### GAME_TAG.cs — 枚举定义（行：1003）

```csharp
UNTOUCHABLE = 448,
```

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 正常状态——可被法术/英雄技能指向 |
| 1 | 不可触碰——等同于免疫 + 无法被指向 + 排除于磁力/计数/休眠等交互 |

所有 11 处客户端消费代码均使用 `HasTag()` 检查（只关心 tag 是否存在），确定为布尔标记。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 120 | 全部值 = 1，全部 isReferenceTag: false，分布在 120 张不同卡牌 |

120 张卡牌在 dbf 中直接配置了 UNTOUCHABLE = 1，推测这些卡牌在设计上为不可交互的实体（如冒险模式 boss、场景物件等）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMMUNE | 240 | UNTOUCHABLE 在 `IsImmune()` 中与 IMMUNE 并列，具有等效免疫行为 |
| CANT_BE_TARGETED_BY_SPELLS | 211 | 与 UNTOUCHABLE 在 `CanBeTargetedBySpells()` 中并列检查 |
| CANT_BE_TARGETED_BY_HERO_POWERS | 239 | 与 UNTOUCHABLE 在 `CanBeTargetedByHeroPowers()` 中并列检查 |
| HEAVILY_ARMORED | 421 | 同为 Hero_06ah_EyeScalar 中检查的状态效果 |
