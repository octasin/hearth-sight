# BACON_GUIDE_RELATED_CARD (4314)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: GetTag, 2 files, 2 call sites | depth: standard
> `_classify.py` → dbf: 34 records (CARD_TAG) | card_tag: 34 cards
> dbf_richness: normal

## 机制

此 tag 存储一个卡牌 DBID，指向酒馆战棋中与某随从"关联"的另一张卡牌——通常用于英雄选择阶段的随从图鉴（Minion Gallery）和引导浮标（Guide Puck）中展示关联卡牌。

当用户在酒馆战棋随从图鉴或英雄选择界面中查看某张随从时，游戏读取此 tag 的值，若值非 0，则用此 DBID 加载关联卡牌的 EntityDef 并展示（如 hover 时显示关联随从的大卡）。若此 tag 为 0，则回退到 `BACON_EVOLUTION_CARD_ID`（进化形态）。

### 值的来源

dbf 中 34 条 CARD_TAG 记录——在卡牌数据中静态配置关联卡牌的 DBID。

### 生命周期

卡牌加载时从 dbf 读取，对局/UI 期间不变。

## 代码引用

### BattlegroundsGuidePuck.cs — widget 设置（行 82）

```csharp
EntityDef entityDef = cardActor.GetEntityDef();
if (entityDef == null)
{
    return;
}
if (entityDef.GetTag(GAME_TAG.BACON_GUIDE_RELATED_CARD) == 0)
{
    entityDef.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_ID);
}
```

在 Guide Puck（引导浮标）中设置关联图标时，读取此 tag。若值为 0，回退到 `BACON_EVOLUTION_CARD_ID` 作为关联卡牌。

### BattlegroundsMinionGalleryManager.cs — `SetBigCard()`（行 132）

```csharp
int tag = entityDef.GetTag(GAME_TAG.BACON_GUIDE_RELATED_CARD);
if (tag == 0)
{
    tag = entityDef.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_ID);
}
if (tag != 0)
{
    EntityDef entityDef2 = DefLoader.Get().GetEntityDef(GameUtils.TranslateDbIdToCardId(tag, false));
    if (this.RelatedCardHasPlayActor(entityDef2))
    {
        bool flag2 = this.m_guideDataModel.RelatedCard == null || this.m_guideDataModel.RelatedCard.CardId != entityDef2.GetCardId();
```

在随从图鉴的大卡显示逻辑中，读取此 tag 的值（DBID），将其转换为 CardId 后加载 EntityDef，用于展示"关联卡牌"区域。同样在值为 0 时回退到 `BACON_EVOLUTION_CARD_ID`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_EVOLUTION_CARD_ID | 2519 | 回退关联——当 BACON_GUIDE_RELATED_CARD 为 0 时使用此 tag 的值 |
| BACON_EVOLUTION_CARD_ID_2 | 3778 | 第二进化形态，同类关联机制 |

## 值语义

**类型**：数值（引用——卡牌 DBID）

| 值 | 含义 |
|----|------|
| 0 | 无关联卡牌（回退到 BACON_EVOLUTION_CARD_ID） |
| N | 关联卡牌的 DBID |
