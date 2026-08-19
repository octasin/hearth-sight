# GHOSTLY (785)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 2 条记录 (CARD_TAG.json 2) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证

## 机制

GHOSTLY 是"幽灵"外观标记 tag。拥有此 tag 的卡牌在场上呈现半透明/幽灵般的视觉效果，入场和离场时播放专用特效。

客户端有三处消费代码：(1) ActorNames.cs 在获取 zone actor 预制体名称时检查此 tag，决定使用何种视觉呈现；(2) Card.cs 在入场动画选择时，如果卡牌在手中且有 GHOSTLY tag，使用 `GHOSTLY_SUMMON_IN` 特效替代普通 `SUMMON_IN`；(3) Card.cs 在获取离场（null zone）特效时，如果卡牌有 GHOSTLY tag、在友方且来源是手牌区，使用 `GHOSTLY_DEATH` 特效。

CARD_TAG 中仅 2 条记录（cardId 48265 和 51037），值全为 1、isPowerKeywordTag=2——说明这两张卡牌通过 Power 关键字系统获得此 tag，而非普通静态配置。tag 值可能在对局中由卡牌效果动态设置（如某法术效果"使一个随从获得幽灵形态"）。

## 代码引用

### ActorNames.cs — `GetZoneActor()` 中的 actor 选择（行：52-56）
```csharp
public static string GetZoneActor(EntityBase entityBase, TAG_ZONE zoneTag, Player controller, TAG_PREMIUM premium, bool forceRevealed = false)
{
	TAG_CARDTYPE cardType = entityBase.GetCardType();
	TAG_CLASS @class = entityBase.GetClass();
	bool flag = entityBase.HasTag(GAME_TAG.GHOSTLY);
```
在获取区域 actor 时，将 HasTag(GHOStLY) 的结果存入 `flag` 变量，后续用于选择特定的幽灵外观预制体（`flag` 传递给 actor 名称解析逻辑，影响最终加载的 prefab）。

### Card.cs — 入场特效选择（行：4776-4785）
```csharp
if (this.m_zone is ZoneHand)
{
	if (this.m_entity.HasTag(GAME_TAG.GHOSTLY))
	{
		spellType = SpellType.GHOSTLY_SUMMON_IN;
	}
	if (this.m_entity.HasTag(GAME_TAG.CREATED_AS_ON_PLAY_REPLACEMENT))
	{
		spellType = this.GetBestReplacementWhenPlayedSpell(this.m_entity);
	}
}
```
当卡牌从手牌区入场时，检查是否有 GHOSTLY tag——如果有，入场特效从默认 `SUMMON_IN` 切换为 `GHOSTLY_SUMMON_IN`（幽灵入场动画）。

### Card.cs — `GetBestNullZoneSpell()` 离场特效选择（行：10507-10514）
```csharp
private Spell GetBestNullZoneSpell()
{
	if (this.m_entity.HasTag(GAME_TAG.IS_USING_PASS_OPTION))
	{
		return this.m_actor.GetSpell(SpellType.ENTER_PORTAL);
	}
	if (this.m_entity.HasTag(GAME_TAG.GHOSTLY) && this.GetControllerSide() == global::Player.Side.FRIENDLY && this.m_prevZone is ZoneHand && this.m_actor != null)
	{
		return this.m_actor.GetSpell(SpellType.GHOSTLY_DEATH);
	}
```
当实体离开棋盘区域时，如果同时满足四个条件——有 GHOSTLY tag、属于友方、来源是手牌区、actor 存在——则返回 `GHOSTLY_DEATH` 特效（幽灵消散动画）。此检查在 `IS_USING_PASS_OPTION`（传送门特效）之后，优先级中等。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ONE_SIDED_GHOSTLY | 648 | 单侧幽灵——推测仅在己方或对方显示幽灵效果（GHOSTLY 的细粒度控制版本） |
| OPPONENT_SIDE_GHOSTLY | 1609 | 对方侧幽灵——推测仅在对手视角显示幽灵效果 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不是幽灵（默认——普通外观和入场/离场特效） |
| 1 | 是幽灵——所有 2 条 CARD_TAG 记录均为 1；触发幽灵外观、GHOSTLY_SUMMON_IN 入场特效和 GHOSTLY_DEATH 离场特效 |

## dbf 数据

CARD_TAG 中 2 条记录（cardId 48265, 51037），值全为 1，isPowerKeywordTag=2——这两张卡牌通过 Power 关键字系统获取此 tag（可能由某些卡牌效果触发临时赋予）。无 KEYWORD_TEXT 记录。
