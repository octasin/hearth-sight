# LIFESTEAL (685)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 4 call sites | 🔵 客户端可验证
> `_query_dbf_tag.py` → 326 records (CARD_TAG 315 + KEYWORD_TEXT 1 + SUBSET_RULE 10) | `_query_card_tag.py` → 315 cards

## 机制

LIFESTEAL 是炉石的"吸血"关键词——具有吸血的随从/英雄造成伤害时，为英雄恢复等量的生命值。此 tag 为布尔型标记，值为 1 表示该实体具有吸血效果。

客户端中的消费代码全部为视觉/提示目的——吸血的实际治疗效果由服务端计算和执行，客户端仅通过此 tag 判断是否显示"吸血会造成伤害"或"吸血治疗会转为伤害"的视觉提示：

1. **Card.cs**：两个方法 `CanPlayHealingDoesDamageHint()` 和 `CanPlayLifestealDoesDamageHint()` 使用 LIFESTEAL 判断是否需要播放特殊的视觉提示（当治疗被转换为伤害时）。

2. **EntityBase.cs**：`HasLifesteal()` 便捷方法——封装 `HasTag(GAME_TAG.LIFESTEAL)`，供代码中其他位置使用。

3. **RewindGameSpellController.cs**：在倒回游戏动画中，LIFESTEAL 被列为需要追踪的 tag 之一——回放时需要同步此 tag 的状态。

值来源于 dbf 静态配置——315 张卡牌的 CARD_TAG 中 LIFESTEAL=1。isPowerKeywordTag=223，说明大部分吸血卡牌在 power 系统中通过此 tag 驱动关键词文本生成。

## 代码引用

### Card.cs — `CanPlayHealingDoesDamageHint()`（行：1298）

```csharp
// Token: 0x060124B8 RID: 74936 RVA: 0x0061F628 File Offset: 0x0061D828
public bool CanPlayHealingDoesDamageHint()
{
	return this.IsShown() && this.m_entity != null && !(this.m_actor == null) && this.m_actor.IsShown() && (this.m_entity.HasTag(GAME_TAG.AFFECTED_BY_HEALING_DOES_DAMAGE) || this.m_entity.HasTag(GAME_TAG.LIFESTEAL) || this.m_entity.GetCardTextBuilder().ContainsBonusHealingToken(this.m_entity));
}
```

判断是否需要播放"治疗转伤害"视觉提示——满足以下任一条件时触发：实体有 AFFECTED_BY_HEALING_DOES_DAMAGE、有 LIFESTEAL、或卡牌文本含 bonus healing token。吸血在此处作为触发条件之一——因为吸血本质是治疗，当存在治疗转伤害的效果时（如某些牧师卡牌），吸血需要显示特殊视觉提示。

### Card.cs — `CanPlayLifestealDoesDamageHint()`（行：1304）

```csharp
// Token: 0x060124B9 RID: 74937 RVA: 0x0061F6A4 File Offset: 0x0061D8A4
public bool CanPlayLifestealDoesDamageHint()
{
	return this.IsShown() && this.m_entity != null && !(this.m_actor == null) && this.m_actor.IsShown() && this.m_entity.HasTag(GAME_TAG.LIFESTEAL);
}
```

判断是否需要播放"吸血造成伤害"视觉提示——纯粹基于 LIFESTEAL tag。当吸血效果因某些机制（如治疗转伤害）实际对英雄造成伤害而非治疗时触发。

### EntityBase.cs — `HasLifesteal()`（行：286）

```csharp
// Token: 0x06013059 RID: 77913 RVA: 0x0011AFB6 File Offset: 0x001191B6
public bool HasLifesteal()
{
	return this.HasTag(GAME_TAG.LIFESTEAL);
}
```

便捷方法封装——供代码中其他位置判断实体是否具有吸血效果使用。

### RewindGameSpellController.cs — 倒回动画 tag 列表（行：200）

```csharp
	GAME_TAG.ZONE_POSITION,
	GAME_TAG.DAMAGE,
	GAME_TAG.HEALTH,
	GAME_TAG.ATK,
	GAME_TAG.SILENCED,
	GAME_TAG.IMMUNE,
	GAME_TAG.DIVINE_SHIELD,
	GAME_TAG.TAUNT,
	GAME_TAG.REBORN,
	GAME_TAG.DEATHRATTLE,
	GAME_TAG.LIFESTEAL,
	GAME_TAG.TRIGGER_VISUAL,
	GAME_TAG.POISONOUS,
	GAME_TAG.BATTLECRY,
	GAME_TAG.SPELLPOWER,
	GAME_TAG.RUSH,
	GAME_TAG.WINDFURY,
	GAME_TAG.ELUSIVE,
	GAME_TAG.CANT_BE_TARGETED_BY_HERO_POWERS,
	GAME_TAG.ELITE,
```

倒回游戏动画（时光龙等效果）需要追踪的 tag 列表——在动画回放过程中这些 tag 的状态变化会被还原。LIFESTEAL 作为关键词 tag 列入此列表。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| AFFECTED_BY_HEALING_DOES_DAMAGE | 1118 | Card.cs 中与 LIFESTEAL 并列判断——两者都可能触发"治疗转伤害"视觉提示 |
| LIFESTEAL_DOES_DAMAGE_HINT | 1774 | 命名关联——推测用于标记需要显示"吸血造成伤害"提示的实体 |
| LIFESTEAL_DAMAGES_OPPOSING_HERO | 1675 | 命名关联——推测用于标记吸血对敌方英雄造成伤害的场景 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无吸血效果（默认） |
| 1 | 具有吸血效果——造成伤害时恢复等量生命值 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 315 | 所有记录 tagValue=1；isReferenceTag=94，isPowerKeywordTag=223（power 系统中用于关键词文本生成） |
| KEYWORD_TEXT | 1 | m_ID=38, m_name=GLOBAL_KEYWORD_LIFESTEAL, m_noteDesc="Lifesteal"，用于卡牌文本中的吸血关键词显示 |
| SUBSET_RULE | 10 | 10 条子集规则引用此 tag（部分 minValue=1 用于匹配吸血牌，部分 minValue=0 用于匹配非吸血牌） |
