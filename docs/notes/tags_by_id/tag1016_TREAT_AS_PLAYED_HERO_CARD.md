# TREAT_AS_PLAYED_HERO_CARD (1016)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 5 records (CARD_TAG.json) | `_query_card_tag.py` → 5 cards

## 机制

标记一张随从卡牌在进入英雄区域时应被视为"打出的英雄牌"，触发英雄召唤的完整入场特效。

客户端中有两个消费点，分别位于 Card.cs 中处理英雄转换的 `Process_OldActorIsNull_NullZoneToHero` 方法和另一个英雄过渡逻辑中。两者的行为一致：当实体拥有此 tag 且未同时拥有 SUPPRESS_HERO_STANDARD_SUMMON_FX 时，执行标准英雄召唤流程——隐藏旧英雄卡牌、隐藏旧英雄属性面板、播放标准英雄登场法术特效。

该 tag 与 SUPPRESS_HERO_STANDARD_SUMMON_FX 协同工作：后者可以抑制此 tag 触发的特效，用于需要跳过英雄入场动画的场景。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 5 条记录，全部值为 1。

### 生命周期

卡牌进入英雄区域（ZoneHero）时由客户端读取。对局中不变——写入方在服务端。

## 代码引用

### Card.cs — `Process_OldActorIsNull_NullZoneToHero()`（行：7084-7097）
```csharp
private void Process_OldActorIsNull_NullZoneToHero(Actor oldActor, ref bool transitionHandled)
{
    Entity entity = this.m_entity;
    GameState.Get().GetGameEntity().UpdateNameDisplay();
    if (entity.HasTag(GAME_TAG.TREAT_AS_PLAYED_HERO_CARD) 
        && !entity.HasTag(GAME_TAG.SUPPRESS_HERO_STANDARD_SUMMON_FX))
    {
        Card oldHeroCard = HeroCustomSummonSpell.GetOldHeroCard(entity.GetCard());
        if (oldHeroCard != null)
        {
            entity.GetCard().GetActor().Hide();
            HeroCustomSummonSpell.HideStats(oldHeroCard);
            oldHeroCard.SetDelayBeforeHideInNullZoneVisuals(0.8f);
        }
        this.ActivateStandardSpawnHeroSpell();
```
当旧 Actor 为 null 且区域过渡目标为英雄区域时，检查实体是否有 TREAT_AS_PLAYED_HERO_CARD。若满足条件，隐藏旧英雄卡牌和属性面板，然后播放标准英雄召唤法术特效。

### Card.cs — `OnActorReady()` / 英雄区域过渡（行：7753-7766）
```csharp
else if (this.m_prevZone == null && this.m_zone is ZoneHero)
{
    Entity entity2 = this.m_entity;
    GameState.Get().GetGameEntity().UpdateNameDisplay();
    if (entity2.HasTag(GAME_TAG.TREAT_AS_PLAYED_HERO_CARD) 
        && !entity2.HasTag(GAME_TAG.SUPPRESS_HERO_STANDARD_SUMMON_FX))
    {
        Card oldHeroCard = HeroCustomSummonSpell.GetOldHeroCard(entity2.GetCard());
        if (oldHeroCard != null)
        {
            entity2.GetCard().GetActor().Hide();
            HeroCustomSummonSpell.HideStats(oldHeroCard);
            oldHeroCard.SetDelayBeforeHideInNullZoneVisuals(0.8f);
        }
        this.ActivateStandardSpawnHeroSpell();
```
第二处消费代码的逻辑与第一处完全相同。两处代码覆盖了英雄转换的两种场景：第一处 `Process_OldActorIsNull_NullZoneToHero` 是专门处理旧 Actor 已销毁、当前实体首次进入 NullZone 后过渡到 ZoneHero 的路径；第二处在 `OnActorReady()` 的主流程中处理 `m_prevZone == null`（即实体无前一个区域记录）直接进入 ZoneHero 的路径。两个路径最终效果相同，只是触发时机和前置条件不同。

### GAME_TAG.cs — 枚举定义（行：681）
```csharp
TREAT_AS_PLAYED_HERO_CARD = 1016,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SUPPRESS_HERO_STANDARD_SUMMON_FX | 3438 | 协同：当此 tag 存在时，抑制 TREAT_AS_PLAYED_HERO_CARD 触发的英雄召唤特效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 普通随从——进入英雄区域时不触发英雄召唤特效 |
| 1 | 视为英雄牌——进入英雄区域时播放标准英雄召唤入场特效 |
