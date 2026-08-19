# CHOOSE_ONE (443)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites | 🔵 客户端可验证
> `_query_dbf_tag.py` → 221 records (CARD_TAG 216 + SUBSET_RULE 5) | `_query_card_tag.py` → 216 cards

## 机制

CHOOSE_ONE 是炉石的关键词机制——卡牌打出时从两个（或三个）效果中选择一个执行。此 tag 为布尔型标记，值为 1 表示该卡牌是抉择（Choose One）牌。

客户端中对 CHOOSE_ONE 的消费代码仅出现在 `Player.UpdateChooseBoth()` 方法中——用于判断卡牌是否为抉择牌，以决定是否触发 CHOOSE_BOTH 视觉特效（抉择牌的"两者都选"高亮动画）。抉择的实际选项逻辑（两个效果的选择、UI 展示）由服务端控制，客户端不直接通过此 tag 驱动选项行为。

值的来源是 dbf 静态配置——216 张卡牌的 CARD_TAG 中 CHOOSE_ONE=1。此值在 dbf 中固定，对局中不会变化。

## 代码引用

### Player.cs — `UpdateChooseBoth()`（行：2213）

```csharp
// Token: 0x06005896 RID: 22678 RVA: 0x002DF39C File Offset: 0x002DD59C
private void UpdateChooseBoth(Card card)
{
	if (card == null)
	{
		return;
	}
	if (!card.CanShowActorVisuals())
	{
		return;
	}
	Entity entity = card.GetEntity();
	if (!entity.HasTag(GAME_TAG.CHOOSE_ONE))
	{
		return;
	}
	Actor actor = card.GetActor();
	SpellType spellType = SpellType.CHOOSE_BOTH;
	if ((entity.HasTag(GAME_TAG.CHOOSE_BOTH) || base.HasTag(GAME_TAG.CHOOSE_BOTH)) && GameState.Get().IsValidOption(entity, null))
	{
		SpellUtils.ActivateBirthIfNecessary(actor.GetSpell(spellType));
		return;
	}
	SpellUtils.ActivateDeathIfNecessary(actor.GetSpellIfLoaded(spellType));
}
```

消费逻辑：先用 CHOOSE_ONE 判断是否为抉择牌 → 再检查是否有 CHOOSE_BOTH 效果（如范达尔·鹿盔赋予的"抉择：两者都选"能力）→ 如果有且选项仍有效则激活 birth spell（高亮特效），否则激活 death spell（移除高亮）。这是一个纯视觉响应——只控制演员/卡牌上的 CHOOSE_BOTH 特效开关。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CHOOSE_BOTH | 419 | 同方法中使用——CHOOSE_ONE 为前置判断（是否为抉择牌），CHOOSE_BOTH 决定触发哪种视觉特效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非抉择牌（默认） |
| 1 | 抉择牌——打牌时需从多个效果中选择 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 216 | 所有记录 tagValue=1；isReferenceTag=23（标记为引用 tag 的卡牌），isPowerKeywordTag=73（标记为 power 关键词） |
| SUBSET_RULE | 5 | 5 条子集规则引用此 tag（ruleType=1, minValue=1, maxValue=1）——用于将抉择牌归入特定卡牌子集 |
