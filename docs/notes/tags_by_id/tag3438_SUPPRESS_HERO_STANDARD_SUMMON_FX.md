# SUPPRESS_HERO_STANDARD_SUMMON_FX (3438)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 1 files, 2 call sites
> `_query_dbf_tag.py` -> 1 records (CARD_TAG.json) | `_query_card_tag.py` -> 1 cards
> Blue circle 客户端可验证

## 机制

此 tag 抑制英雄替换时的标准召唤特效。当一张卡牌被标记为"视为已打出的英雄牌"（`TREAT_AS_PLAYED_HERO_CARD`）时，通常会有标准的英雄召唤入场动画（英雄替换动画）。如果同时带有 SUPPRESS_HERO_STANDARD_SUMMON_FX = 1，则跳过标准动画，让自定义动画（如 `HeroCustomSummonSpell`）接管。

客户端消费在 Card.cs 两个位置（行 7088 和 7757），均在 `TREAT_AS_PLAYED_HERO_CARD` 检查之后：

```csharp
if (entity.HasTag(GAME_TAG.TREAT_AS_PLAYED_HERO_CARD) && !entity.HasTag(GAME_TAG.SUPPRESS_HERO_STANDARD_SUMMON_FX))
{
    // 执行标准英雄替换动画：隐藏旧英雄、延迟 null zone 视觉等
}
```

逻辑：如果实体有 TREAT_AS_PLAYED_HERO_CARD 且**没有** SUPPRESS_HERO_STANDARD_SUMMON_FX → 执行标准动画。有 SUPPRESS_HERO_STANDARD_SUMMON_FX → 跳过（留给自定义 spell 处理）。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——1 张卡牌带有此 tag，值为 1。推测这张卡牌有自定义英雄召唤特效，需要抑制标准特效。

### 生命周期

卡牌在 dbf 中静态配置。客户端在英雄实体进入 ZoneHero（英雄区）时读取，决定是否播放标准英雄召唤动画。

## 代码引用

### Card.cs — `Process_OldActorIsNull_NullZoneToHero()`（行：7084-7096）

```csharp
private void Process_OldActorIsNull_NullZoneToHero(Actor oldActor, ref bool transitionHandled)
{
    global::Entity entity = this.m_entity;
    GameState.Get().GetGameEntity().UpdateNameDisplay();
    if (entity.HasTag(GAME_TAG.TREAT_AS_PLAYED_HERO_CARD) && !entity.HasTag(GAME_TAG.SUPPRESS_HERO_STANDARD_SUMMON_FX))
    {
        global::Card oldHeroCard = HeroCustomSummonSpell.GetOldHeroCard(entity.GetCard());
        if (oldHeroCard != null)
        {
            entity.GetCard().GetActor().Hide();
            HeroCustomSummonSpell.HideStats(oldHeroCard);
            oldHeroCard.SetDelayBeforeHideInNullZoneVisuals(0.8f);
        }
```

旧英雄 actor 为 null 且 zone 变为 Hero 时的处理。TREAT_AS_PLAYED_HERO_CARD 触发了标准英雄替换流程（隐藏旧英雄、延迟视觉），但 SUPPRESS_HERO_STANDARD_SUMMON_FX 可以跳过这段逻辑。

### Card.cs — `TransitionToZone()` 附近的相同检查（行：7753-7765）

```csharp
else if (this.m_prevZone == null && this.m_zone is ZoneHero)
{
    global::Entity entity2 = this.m_entity;
    GameState.Get().GetGameEntity().UpdateNameDisplay();
    if (entity2.HasTag(GAME_TAG.TREAT_AS_PLAYED_HERO_CARD) && !entity2.HasTag(GAME_TAG.SUPPRESS_HERO_STANDARD_SUMMON_FX))
    {
        global::Card oldHeroCard = HeroCustomSummonSpell.GetOldHeroCard(entity2.GetCard());
        if (oldHeroCard != null)
        {
            entity2.GetCard().GetActor().Hide();
            HeroCustomSummonSpell.HideStats(oldHeroCard);
            oldHeroCard.SetDelayBeforeHideInNullZoneVisuals(0.8f);
        }
```

与上一代码块相同的检查模式，在 `TransitionToZone` 的另一分支中（prevZone 为 null 且目标 zone 为 Hero）。

### GAME_TAG.cs — 枚举定义（行：1991）

```csharp
SUPPRESS_HERO_STANDARD_SUMMON_FX = 3438,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TREAT_AS_PLAYED_HERO_CARD | 1016 | 前置条件——触发标准英雄召唤动画的 tag。SUPPRESS 是对其的抑制 |
| HERO_CUSTOM_SUMMON_SPELL | — | 推测与自定义英雄召唤 spell 相关的 tag。未在 GAME_TAG 枚举中找到此名称 |

## 值语义

**类型**：布尔（从代码推断——与 `HasTag` 检查配合，存在即抑制）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 不抑制——播放标准英雄召唤特效 |
| 1 | 抑制标准英雄召唤特效——由自定义特效接管 |

### dbf 记录

1 张卡牌在 CARD_TAG 中配置此 tag，值为 1。
