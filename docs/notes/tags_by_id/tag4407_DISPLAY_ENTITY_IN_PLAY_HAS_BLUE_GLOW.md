# DISPLAY_ENTITY_IN_PLAY_HAS_BLUE_GLOW (4407)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: GetTag, 1 files, 1 call sites | depth: standard
> `_classify.py` → dbf: 0 records () | card_tag: 0 cards
> dbf_richness: sparse — dbf 无记录，纯运行时 tag

## 机制

此 tag 控制在"大卡"（BigCard）视图中额外展示的实体（extra display entity）是否显示蓝色幽灵发光效果。当卡牌带有此 tag 且值非 0 时，其关联的 extraBigCardActor 会激活 GHOSTMODE 法术的 BIRTH 状态，呈现出蓝色半透明的幽灵外观。

该机制用于在游戏内大卡预览中区分"在场上实际存在"和"作为展示/预览存在"的额外实体——蓝色发光提示玩家这是一个预览/展示用实体，而非实际的场上随从。

### 值的来源

推测由服务端设置——当需要在大卡中展示一个非真实场上的关联实体时（如通过 `DISPLAY_ENTITY_IN_PLAY_ID` 指定的展示实体），服务端同时设置此 tag。

### 生命周期

由服务端设置。客户端在大卡渲染时读取。

## 代码引用

### BigCard.cs — 额外大卡渲染（行 325）

```csharp
Entity extraMouseOverBigCardEntity = GameState.Get().GetGameEntity().GetExtraMouseOverBigCardEntity(this.m_card.GetEntity());
if (extraMouseOverBigCardEntity != null)
{
    string bigCardActor = ActorNames.GetBigCardActor(extraMouseOverBigCardEntity);
    if (bigCardActor != "Card_Hidden.prefab:1a94649d257bc284ca6e2962f634a8b9")
    {
        GameObject gameObject = AssetLoader.Get().InstantiatePrefab(bigCardActor, AssetLoadingOptions.IgnorePrefabPosition);
        this.m_extraBigCardActor = gameObject.GetComponent<Actor>();
        this.SetupActor(extraMouseOverBigCardEntity.GetCard(), this.m_extraBigCardActor);
        Entity entity = this.m_card.GetEntity();
        if (entity != null && entity.GetTag(GAME_TAG.DISPLAY_ENTITY_IN_PLAY_HAS_BLUE_GLOW) != 0)
        {
            this.m_extraBigCardActor.ActivateSpellBirthState(SpellType.GHOSTMODE);
        }
```

在 BigCard 渲染额外展示实体时，先获取 extraMouseOverBigCardEntity 并实例化其 Actor。然后检查原始实体是否有 `DISPLAY_ENTITY_IN_PLAY_HAS_BLUE_GLOW` tag——若值非 0，对展示用的 Actor 激活 GHOSTMODE 法术，使其呈现蓝色发光幽灵效果。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DISPLAY_ENTITY_IN_PLAY_ID | 4225 | 同一 BigCard 代码上下文——指定要额外展示哪个实体 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 额外展示实体正常渲染 |
| 1 | 额外展示实体显示蓝色幽灵发光效果 |
