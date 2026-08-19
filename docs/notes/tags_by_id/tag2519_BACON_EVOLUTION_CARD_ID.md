# BACON_EVOLUTION_CARD_ID (2519)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 7 files, 8 call sites
> `_query_dbf_tag.py` → 263 records (CARD_TAG.json) | `_query_card_tag.py` → 263 cards
>
> 🔵 客户端可验证（GetTag, HasTag 存在）

## 机制

BACON_EVOLUTION_CARD_ID 存储酒馆战棋中一张卡牌的"进化目标"卡牌 dbf ID。当卡牌有此 tag 且值非 0 时，客户端将值作为 card DB ID 查找对应的进化后卡牌，并渲染进化预览（Evolution VFX、额外 big card actor 等）。

此 tag 贯穿酒馆战棋的多个 UI 子系统：

1. **Banner（异常卡牌展示）**：读取异常卡牌的进化目标，加载对应的手牌 actor 在旁边展示
2. **BattlegroundsGuidePuck / BattlegroundsMinionGalleryManager（引导/图鉴）**：读取卡牌的进化目标，用于展示关联卡牌信息。优先检查 `BACON_GUIDE_RELATED_CARD`（4314），若无则回退到 BACON_EVOLUTION_CARD_ID
3. **BigCard（大卡牌面板）**：在显示大卡牌时，读取进化目标并加载额外的进化卡牌 actor（带 EvolutionVFX 特效）
4. **Card（手牌交互）**：在手牌 Tooltip 展示时，调用 `SetupEvolutionCards` 方法在卡牌左右侧渲染进化预览卡牌。若 tag 存在且非 0，则加载进化目标 actor 并显示 EvolutionVFX。同时还支持 `BACON_EVOLUTION_CARD_ID_2`（3778）用于第二个进化目标
5. **QuestProgressUI（任务进度）**：更新进化卡牌 actor，若 tag 为 0 则销毁已有的进化 actor
6. **TeammateHandViewer（队友手牌查看）**：在队友手牌查看器中，有进化 tag 的卡牌会影响 tooltip 显示位置（tooltip 显示在卡牌的另一侧）

所有消费代码的共同模式：读取 tag 值 → 若非 0，将值作为 card DB ID 通过 `GameUtils.TranslateDbIdToCardId()` 或 `DefLoader.Get().GetFullDef()` 查找卡牌数据 → 加载进化预览 actor。

tag 的值来自 dbf 静态配置（263 条记录，值为各进化目标的 card DB ID）。客户端仅读取，写入方推测在服务端（dbf 导入时设置）。

## 代码引用

### Banner.cs — 异常卡牌进化展示（行: 347-363）

```csharp
AssetReference assetRef = ActorNames.GetNameWithPremiumType(
    ActorNames.ACTOR_ASSET.BIG_CARD_BG_ANOMALY, TAG_PREMIUM.NORMAL, null, null);
AssetLoader.Get().InstantiatePrefab(assetRef, 
    new PrefabCallback<GameObject>(this.OnHandBGAnomalyActorLoaded), anomalyDBID, 
    AssetLoadingOptions.IgnorePrefabPosition);
this.m_pendingLoadingAnomalyCards++;
using (DefLoader.DisposableFullDef fullDef = DefLoader.Get().GetFullDef(anomalyDBID))
{
    if (fullDef != null)
    {
        int tag = fullDef.EntityDef.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_ID);
        if (tag != 0)
        {
            using (DefLoader.DisposableFullDef fullDef2 = DefLoader.Get().GetFullDef(tag))
            {
                string handActor = ActorNames.GetHandActor(
                    (fullDef2 != null) ? fullDef2.EntityDef : null, TAG_PREMIUM.NORMAL);
                AssetLoader.Get().InstantiatePrefab(handActor, 
                    new PrefabCallback<GameObject>(this.OnBGAnomalyRelatedActorLoaded), tag, 
                    AssetLoadingOptions.IgnorePrefabPosition);
            }
            this.m_pendingLoadingAnomalyCards++;
        }
    }
}
```

读取异常卡牌的进化目标 dbf ID，用该 ID 加载对应的手牌 actor。

### BattlegroundsGuidePuck.cs — 引导 Puck 中的关联卡牌（行: 77-85）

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

此处仅读取 tag 值（结果未赋值给变量——此上下文片段中读取意图不明，推测为上层调用方通过其他路径使用该值）。优先检查 BACON_GUIDE_RELATED_CARD（4314），无则检查 BACON_EVOLUTION_CARD_ID。

### BattlegroundsMinionGalleryManager.cs — 图鉴中的进化卡牌预览（行: 125-149）

```csharp
int tag = entityDef.GetTag(GAME_TAG.BACON_GUIDE_RELATED_CARD);
if (tag == 0)
{
    tag = entityDef.GetTag(GAME_TAG.BACON_EVOLUTION_CARD_ID);
}
if (tag != 0)
{
    EntityDef entityDef2 = DefLoader.Get().GetEntityDef(
        GameUtils.TranslateDbIdToCardId(tag, false));
    if (this.RelatedCardHasPlayActor(entityDef2))
    {
        bool hideCost = entityDef2.GetCardType() == TAG_CARDTYPE.MINION;
        this.m_guideDataModel.RelatedCard = this.CreateCardDataModelForCardID(
            entityDef2.GetCardId(), hideCost, false, null);
        this.m_relatedCardContainer.SetActive(true);
        // ...
    }
}
```

和图鉴 Puck 相同的回退逻辑：优先 BACON_GUIDE_RELATED_CARD，无则用 BACON_EVOLUTION_CARD_ID 查找关联卡牌数据。

### BigCard.cs — 大卡牌面板中的进化展示（行: 335-349）

```csharp
int tag = this.m_card.GetEntity().GetTag(GAME_TAG.BACON_EVOLUTION_CARD_ID);
if (tag > 0)
{
    using (DefLoader.DisposableFullDef fullDef = DefLoader.Get().GetFullDef(tag))
    {
        string evolvingActorPrefab = this.GetEvolvingActorPrefab(fullDef);
        GameObject gameObject2 = AssetLoader.Get().InstantiatePrefab(evolvingActorPrefab, 
            AssetLoadingOptions.IgnorePrefabPosition);
        this.m_extraBigCardActor = gameObject2.GetComponent<Actor>();
        this.m_extraBigCardActor.transform.parent = this.m_bigCardActor.transform;
        this.m_extraBigCardActor.transform.localScale = new Vector3(0.75f, 1f, 0.75f);
        GameObject gameObject3 = GameObjectUtils.FindChildBySubstring(gameObject2, "EvolutionVFX");
        if (gameObject3 != null)
        {
            gameObject3.SetActive(true);
        }
    }
}
```

读取进化目标 dbf ID → 加载进化 actor → 设置缩放和 EvolutionVFX 特效。

### Card.cs — 手牌 Tooltip 进化预览（行: 502-504）

```csharp
if (!(this.m_zone is ZoneSecret) && !this.IsAllowedToShowTooltip() 
    && this.m_entity != null 
    && this.SetupEvolutionCards(ref this.m_evolutionCardActor, 
        GAME_TAG.BACON_EVOLUTION_CARD_ID, 
        global::Card.EVOLUTION_CARD_OFFSET_LEFT, 
        global::Card.EVOLUTION_CARD_OFFSET_RIGHT))
{
    this.SetupEvolutionCards(ref this.m_evolutionCardActor2, 
        GAME_TAG.BACON_EVOLUTION_CARD_ID_2, 
        global::Card.EVOLUTION_CARD_OFFSET_LEFT_2, 
        global::Card.EVOLUTION_CARD_OFFSET_RIGHT_2);
}
```

在手牌交互中，调用 `SetupEvolutionCards` 渲染主进化目标和第二进化目标（BACON_EVOLUTION_CARD_ID_2, 3778）的预览卡牌。

### QuestProgressUI.cs — 任务进度进化卡牌更新（行: 426-442）

```csharp
private void UpdateEvolutionCardActor()
{
    int tag = this.m_originalQuestActor.GetEntity().GetTag(GAME_TAG.BACON_EVOLUTION_CARD_ID);
    if (tag == 0)
    {
        if (this.m_evolutionCardActor != null)
        {
            this.m_evolutionCardActor.Destroy();
        }
        return;
    }
    string text = GameUtils.TranslateDbIdToCardId(tag, false);
    // ...
}
```

在任务进度 UI 中更新进化卡牌 actor。若 tag 为 0（无进化目标），销毁已有的进化 actor。

### TeammateHandViewer.cs — 鼠标悬停时设置进化卡牌（行: 193-198）

```csharp
if (this.ShouldShowTooltips(card))
{
    card.SetupEvolutionCards(ref card.m_evolutionCardActor, 
        GAME_TAG.BACON_EVOLUTION_CARD_ID, 
        Card.EVOLUTION_CARD_OFFSET_LEFT, 
        Card.EVOLUTION_CARD_OFFSET_RIGHT);
    TooltipPanelManager.TooltipBoneSource boneSource = this.ShouldShowCardTooltipOnRight(card) 
        ? TooltipPanelManager.TooltipBoneSource.TOP_RIGHT 
        : TooltipPanelManager.TooltipBoneSource.TOP_LEFT;
    TooltipPanelManager.Get().UpdateKeywordHelp(card, card.GetActor(), boneSource, null, null);
}
```

鼠标悬停在队友手牌上时，调用 `SetupEvolutionCards` 渲染进化预览。此模式与 Card.cs 中的 tooltip 展示逻辑一致。

### TeammateHandViewer.cs — 队友手牌 tooltip 位置判断（行: 530）

```csharp
bool flag = zonePosition <= num;
if (entity.HasTag(GAME_TAG.DISPLAY_CARD_ON_MOUSEOVER) 
    || entity.HasTag(GAME_TAG.DISPLAY_ENTITY_ON_MOUSEOVER) 
    || entity.HasTag(GAME_TAG.BACON_EVOLUTION_CARD_ID) 
    || entity.IsHero())
{
    flag = !flag;
}
return flag;
```

有进化 tag 的卡牌（及 hero、display on mouseover 卡牌）的 tooltip 显示位置与普通卡牌相反。

### GAME_TAG.cs — 枚举定义（行: 77-81）

```csharp
BACON_BUDDY_ENABLED = 2518,
BACON_EVOLUTION_CARD_ID,
BACON_EVOLUTION_CARD_ID_2 = 3778,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 263 | 值分布广泛，共 160+ 个不同值，isReferenceTag: 0 |

263 条 CARD_TAG 记录，值类型为 card DB ID（整数引用）。值分布分散——常见值如 104436（12 条）、126676（8 条），多数值仅出现 1-4 次。无其他 dbf 来源。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_GUIDE_RELATED_CARD | 4314 | BattlegroundsGuidePuck 和 BattlegroundsMinionGalleryManager 中的优先 tag——有值时优先使用，无值时才回退到 BACON_EVOLUTION_CARD_ID |
| BACON_EVOLUTION_CARD_ID_2 | 3778 | Card.cs 中紧随其后检查的第二进化目标——同一 `SetupEvolutionCards` 调用模式，用于支持双进化路线的卡牌 |
| DISPLAY_CARD_ON_MOUSEOVER | 1078 | TeammateHandViewer 中同一条件判断——共同影响 tooltip 显示方向 |
| DISPLAY_ENTITY_ON_MOUSEOVER | 4516 | 同上 |

## 值语义

- 类型：整数引用（card DB ID）
- 值 = 0 或无此 tag：卡牌无进化目标
- 值 = N (N > 0)：N 是进化目标卡牌的 dbf ID，客户端通过 `GameUtils.TranslateDbIdToCardId()` 查找对应的卡牌数据
- 写入方推测在服务端（dbf 导入时设置），客户端只读
