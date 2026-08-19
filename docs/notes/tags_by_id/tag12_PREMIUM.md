# PREMIUM (12)

> **Tier 1** | `_classify.py` → in_index: true, ref_types: [GetTag, HasTag, SetTag], 13 files, 24 call sites | `_classify.py` → depth: deep
> `_classify.py` → 1168 dbf records (CARD_TAG 1166 + SUBSET_RULE 2) | `_query_card_tag.py` → 1166 cards
> 🔵 客户端可验证（GetTag / HasTag / SetTag 存在）

## 机制

控制卡牌品质（NORMAL / GOLDEN / DIAMOND / SIGNATURE）的枚举 tag，对应 `TAG_PREMIUM` 枚举类型。

贯穿游戏全流程——从实体创建、视觉渲染到 UI 显示，几乎所有涉及品质差异的客户端逻辑都通过读取此 tag 决定行为：

- **实体缓存同步**：Entity 在 `OnRealTimeTagChanged` 和 `LoadEntityTags` 两次路径中监听 PREMIUM，实时更新 `m_realTimePremium` 缓存。`ShouldUpdateActorOnChangeEntity` 检测到 PREMIUM 变化时触发 Actor 重建。
- **Actor / 模型 / 入场特效选择**：手牌 Actor 加载、进场法术（NORMAL vs DIAMOND）、进化预览、过场动画等场景中，根据 PREMIUM 值选择不同的 prefab 和 SpellType。
- **品质回退逻辑**：`EntityBase.GetPremiumType()` 实现了品质层级回退——请求 DIAMOND 但实体不含 `HAS_DIAMOND_QUALITY` → 回退 SIGNATURE；不含 `HAS_SIGNATURE_QUALITY` → 回退 GOLDEN。这保证客户端在不支持某品质的情况下优雅降级。
- **UI 特殊面板**：TooltipPanelManager 检查 PREMIUM == SIGNATURE 决定是否显示签名卡牌专属信息面板；ZoneHand 检查签名卡牌强制展示 tooltip。
- **历史牌块复制**：HistoryManager 创建手牌 / fake / 锻造 / 奥秘 / 隐藏等合成实体时，一律从源实体复制 PREMIUM（含回退逻辑），确保 tooltip 与实际品质一致。
- **法术特效**：Crush 粉碎法术根据 PREMIUM 切换普通 / 金色材质；佣兵模式根据 DIAMOND 品质筛选可用表情。

CARD_TAG 配置 1166 条记录，全部 value=1，无引用 tag。dbf 中用"tag 是否存在"来标记卡牌是否支持品质（所有可收集卡牌至少支持 GOLDEN），实际对局中的具体品质值由服务端根据玩家使用的卡牌版本设定。另有 2 条 SUBSET_RULE 记录。

### 值的来源

混合来源：dbf 中配置"卡牌是否拥有此 tag"（二进制标记），实际对局中的具体品质值（0/1/2/3）由服务端根据玩家收藏/套牌设定并通过网络同步。客户端在以下场景写入：CutsceneCardLoader 为过场实体设值，HistoryManager 创建合成实体时从源实体复制。

### 生命周期

实体创建/加载时通过 dbf tags 或网络同步初始化。对局中服务端可通过 tag change 推送新值，客户端 `OnRealTimeTagChanged` 响应更新。`GetPremiumType()` 每次调用时动态计算回退结果——尽管存储值不变，但根据 `HAS_DIAMOND_QUALITY` / `HAS_SIGNATURE_QUALITY` 的真值可能返回不同结果。

## 代码引用

### 读取侧

#### Entity.cs — `OnRealTimeTagChanged()`（行：134-137）

```csharp
if (tag == GAME_TAG.PREMIUM)
{
    this.SetRealTimePremium((TAG_PREMIUM)change.Value);
    return;
}
```

实时 tag 变更时更新品质缓存。

#### Entity.cs — `LoadEntityTags()`（行：2834-2837）

```csharp
if (name == GAME_TAG.PREMIUM)
{
    this.SetRealTimePremium((TAG_PREMIUM)tag.Value);
    continue;
}
```

实体初始加载 tags 时同样写入实时缓存（与 `OnRealTimeTagChanged` 并行路径）。

#### EntityBase.cs — `GetPremiumType()`（行：167-179）

```csharp
public TAG_PREMIUM GetPremiumType()
{
    TAG_PREMIUM tag_PREMIUM = (TAG_PREMIUM)this.GetTag(GAME_TAG.PREMIUM);
    if (tag_PREMIUM == TAG_PREMIUM.DIAMOND && !this.HasTag(GAME_TAG.HAS_DIAMOND_QUALITY))
    {
        tag_PREMIUM = TAG_PREMIUM.SIGNATURE;
    }
    if (tag_PREMIUM == TAG_PREMIUM.SIGNATURE && !this.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY))
    {
        tag_PREMIUM = TAG_PREMIUM.GOLDEN;
    }
    return tag_PREMIUM;
}
```

品质回退链：DIAMOND → SIGNATURE → GOLDEN。通过 `HAS_DIAMOND_QUALITY` / `HAS_SIGNATURE_QUALITY` 验证实体是否真正拥有请求的品质。

#### Entity.cs — `SignatureFrameWillChange()`（行：105-108）

```csharp
private bool SignatureFrameWillChange(string cardId, string changeId)
{
    return !string.IsNullOrEmpty(cardId) && !string.IsNullOrEmpty(changeId)
        && base.GetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM) == TAG_PREMIUM.SIGNATURE
        && ActorNames.GetSignatureFrameId(cardId) != ActorNames.GetSignatureFrameId(changeId);
}
```

签名品质卡牌在 cardId 变更时检查是否需要更新签名卡框。

#### Entity.cs — `ShouldUpdateActorOnChangeEntity()`（行：111-114）

```csharp
private bool ShouldUpdateActorOnChangeEntity(Network.HistChangeEntity changeEntity)
{
    return this.IsTagChanged(changeEntity, GAME_TAG.CARDTYPE)
        || base.GetTag(GAME_TAG.CARDTYPE) != (int)this.m_realTimeCardType
        || this.IsTagChanged(changeEntity, GAME_TAG.PREMIUM)
        || base.GetTag(GAME_TAG.PREMIUM) != (int)this.m_realTimePremium
        || this.IsTagChanged(changeEntity, GAME_TAG.LETTUCE_MERCENARY)
        || this.SignatureFrameWillChange(base.m_cardId, changeEntity.Entity.CardID);
}
```

PREMIUM 变化（包括缓存值不一致）触发 Actor 重建。

### Actor / 特效选择

#### Card.cs — `NotifyMousedOver()`（行：299-313）

```csharp
TAG_PREMIUM tag = (TAG_PREMIUM)entityDef.GetTag(GAME_TAG.PREMIUM);
GameObject gameObject = AssetLoader.Get().InstantiatePrefab(
    ActorNames.GetHandActor(entityDef, tag), AssetLoadingOptions.IgnorePrefabPosition);
if (gameObject == null)
{
    Log.Gameplay.PrintError("Card.NotifyMousedOver(): Unable to load Hand Actor for entity def {0}.",
        new object[] { entityDef });
    return false;
}
LayerUtils.SetLayer(gameObject, base.gameObject.layer, null);
gameObject.transform.parent = base.gameObject.transform;
TransformUtil.Identity(gameObject);
evolutionActor = gameObject.GetComponentInChildren<Actor>();
evolutionActor.SetPremium(tag);
```

鼠标悬停预览 Actor 根据 PREMIUM 值选择对应品质的手牌模型。

#### Card.cs — `ActivateDefaultSpawnSpell()`（行：4766-4784）

```csharp
private void ActivateDefaultSpawnSpell(ISpellCallbackHandler<Spell>.FinishedCallback finishedCallback)
{
    this.m_inputEnabled = false;
    this.m_actor.ToggleForceIdle(true);
    int tag = this.m_entity.GetTag(GAME_TAG.PREMIUM);
    SpellType spellType = SpellType.SUMMON_IN;
    if (tag == 2)
    {
        spellType = SpellType.SUMMON_IN_DIAMOND;
    }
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

进场法术选择：PREMIUM==2（DIAMOND）使用专属钻石入场法术 `SUMMON_IN_DIAMOND`。

#### AlphaTool.cs — `CreateActor()`（行：523-534）

```csharp
if (entityDef.GetTag(GAME_TAG.PREMIUM) == 1)
{
    premiumType = TAG_PREMIUM.GOLDEN;
}
else if (entityDef.GetTag(GAME_TAG.PREMIUM) == 2)
{
    premiumType = TAG_PREMIUM.DIAMOND;
}
else if (entityDef.GetTag(GAME_TAG.PREMIUM) == 3)
{
    premiumType = TAG_PREMIUM.SIGNATURE;
}
```

AlphaTool 调试工具中根据 PREMIUM 值映射到枚举，用于后续加载对应品质的 CardDef。

#### BigCard.cs — `GetEvolvingActorPrefab()`（行：379-407）

```csharp
private string GetEvolvingActorPrefab(DefLoader.DisposableFullDef evolvingCardDef)
{
    if (evolvingCardDef == null || evolvingCardDef.EntityDef == null)
    {
        return string.Empty;
    }
    EntityDef entityDef = evolvingCardDef.EntityDef;
    if (entityDef.GetTag(GAME_TAG.CARDTYPE) != 10)
    {
        return ActorNames.GetHandActor(entityDef,
            (TAG_PREMIUM)entityDef.GetTag(GAME_TAG.PREMIUM));
    }
    bool flag = this.m_card.GetEntity().IsControlledByFriendlySidePlayer();
    if (this.m_card.GetPremium() > TAG_PREMIUM.NORMAL)
    {
        if (flag)
        {
            return "History_HeroPower_Premium.prefab:081da807b95b8495e9f16825c5164787";
        }
        return "History_HeroPower_Opponent_Premium.prefab:82e1456f33aae4b3d9b2dac73aaa3ffa";
    }
    else
    {
        if (flag)
        {
            return "History_HeroPower.prefab:e73edf8ccea2b11429093f7a448eef53";
        }
        return "History_HeroPower_Opponent.prefab:a99d23d6e8630f94b96a8e096fffb16f";
    }
}
```

进化卡牌预览 Actor 加载：非英雄技能牌根据 PREMIUM 选 prefab；英雄技能牌根据品质是否大于 NORMAL 选择金色/普通历史英雄技能 prefab。

#### DemonicProjectPlaySpell.cs — `LoadActor()`（行：117-138）

```csharp
private void LoadActor(GAME_TAG tagDataEntity, GAME_TAG tagDataNum, bool friendly)
{
    Entity entity = base.GetSourceCard().GetEntity();
    if (!entity.HasTag(tagDataNum))
    {
        return;
    }
    this.m_numNewActorsInLoading++;
    EntityBase entity2 = GameState.Get().GetEntity(entity.GetTag(tagDataEntity));
    int tag = entity.GetTag(tagDataNum);
    TAG_PREMIUM tag_PREMIUM = (entity2.HasTag(GAME_TAG.PREMIUM)
        || entity.HasTag(GAME_TAG.PREMIUM))
        ? TAG_PREMIUM.GOLDEN
        : TAG_PREMIUM.NORMAL;
    Player.Side playerSide = friendly ? Player.Side.FRIENDLY : Player.Side.OPPOSING;
    EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
    string handActor = ActorNames.GetHandActor(entityDef, tag_PREMIUM);
    AssetLoader.Get().InstantiatePrefab(handActor,
        new PrefabCallback<GameObject>(this.OnActorLoaded), callbackData,
        AssetLoadingOptions.IgnorePrefabPosition);
}
```

恶魔计划法术加载变形目标 Actor：源实体或目标实体任一有 PREMIUM tag 则按金色品质加载 Actor。

#### Crush.cs — `OnAction()`（行：10-40）

```csharp
protected override void OnAction(SpellStateType prevStateType)
{
    base.OnAction(prevStateType);
    Entity entity = base.GetSourceCard().GetEntity();
    Actor actor = GameObjectUtils.FindComponentInParents<Actor>(this);
    GameObject gameObject = this.m_minionPieces.m_main;
    bool flag = entity.HasTag(GAME_TAG.PREMIUM);
    if (flag)
    {
        gameObject = this.m_minionPieces.m_premium;
        RenderUtils.EnableRenderers(this.m_minionPieces.m_main, false);
    }
    GameObject portraitMesh = actor.GetPortraitMesh();
    gameObject.GetComponent<Renderer>().SetMaterial(
        portraitMesh.GetComponent<Renderer>().GetSharedMaterial());
    gameObject.SetActive(true);
    RenderUtils.EnableRenderers(gameObject, true);
    if (entity.HasTaunt())
    {
        if (flag)
        {
            this.m_minionPieces.m_taunt.GetComponent<Renderer>()
                .SetMaterial(this.m_premiumTauntMaterial);
        }
        this.m_minionPieces.m_taunt.SetActive(true);
        RenderUtils.EnableRenderers(this.m_minionPieces.m_taunt, true);
    }
    if (entity.IsElite())
    {
        if (flag)
        {
            this.m_minionPieces.m_legendary.GetComponent<Renderer>()
                .SetMaterial(this.m_premiumEliteMaterial);
        }
```

粉碎（Crush）法术根据 PREMIUM 切换金色材质：主模型、嘲讽边框、传说龙框均有独立的金色材质变体。

#### StarshipHUDManager.cs — `UpdateStarshipPieces()`（行：213-223）

```csharp
for (int i = 0; i < subcardEntityIds.Count; i++)
{
    Entity entity = gameState.GetEntity(subcardEntityIds[i]);
    Card card = entity.GetCard();
    if (entity != null && entity.HasTag(GAME_TAG.STARSHIP_PIECE) && !card.GetActor())
    {
        TAG_PREMIUM tag = (TAG_PREMIUM)entity.GetTag(GAME_TAG.PREMIUM);
        card.UpdateActor(true, ActorNames.GetHandActorByTags(entity, tag));
        card.GetActor().Hide();
    }
}
```

星舰组件展示：根据 PREMIUM 选择对应品质的 Actor prefab。

### UI / Tooltip

#### TooltipPanelManager.cs — `SetupSignatureInfoPanelIfNecessary()`（行：1268-1288）

```csharp
private void SetupSignatureInfoPanelIfNecessary(EntityBase entityBase)
{
    if (entityBase == null)
    {
        return;
    }
    if (entityBase.HasTag(GAME_TAG.PREMIUM))
    {
        if (entityBase.GetTag(GAME_TAG.PREMIUM) != 3)
        {
            return;
        }
    }
    else if (this.m_actor != null
        && this.m_actor.GetPremium() != TAG_PREMIUM.SIGNATURE)
    {
        return;
    }
    if (ActorNames.SignatureFrameHasPowersText(entityBase.GetCardId()))
    {
        return;
    }
```

签名卡牌专属信息面板：PREMIUM == 3（SIGNATURE）时显示，否则不展示。有双重判断路径——先查 tag，再查 Actor 缓存的品质值。

#### ZoneHand.cs — `ShouldShowTooltips()`（行：696-714）

```csharp
private bool ShouldShowTooltips(Card card)
{
    if (card == null)
    {
        return false;
    }
    if (card.GetEntity() == null)
    {
        return true;
    }
    if (card.GetEntity().GetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM) == TAG_PREMIUM.SIGNATURE)
    {
        return true;
    }
    if (!UniversalInputManager.UsePhoneUI)
    {
        return true;
    }
    if (!this.m_handEnlarged)
    {
        return !card.ShouldShowCardsInTooltip();
    }
```

手牌 tooltip 显示逻辑：签名品质卡牌强制展示 tooltip（即使手机 UI 且手牌未放大）。

### 写入侧

#### CutsceneCardLoader.cs — `CreateEntity()`（行：286-304）

```csharp
if (GameUtils.TryGetCardTagRecords(this.m_cardId, out list))
{
    foreach (CardTagDbfRecord cardTagDbfRecord in list)
    {
        entity.SetTag(cardTagDbfRecord.TagId, cardTagDbfRecord.TagValue);
    }
}
entity.SetTag<TAG_CARDTYPE>(GAME_TAG.CARDTYPE, type);
entity.SetTag<TAG_CARDTYPE>(GAME_TAG.CUTSCENE_CARD_TYPE, type);
entity.SetTag<TAG_ZONE>(GAME_TAG.ZONE, zone);
entity.SetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM, premium);
this.m_card.SetEntity(entity);
```

过场动画中创建实体时直接设置 PREMIUM 值（`premium` 参数由调用方传入）。

#### HistoryManager.cs — `CreateHandCraftedEntity()`（行：74-86）

```csharp
global::Entity entity2 = new global::Entity();
EntityDef entityDef = DefLoader.Get().GetEntityDef(text);
entity2.InitCard();
entity2.ReplaceTags(entityDef.GetTags());
entity2.LoadCard(text, null, false);
entity2.SetTag(GAME_TAG.CONTROLLER, entity.GetControllerId());
entity2.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);
entity2.SetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM, entity.GetPremiumType());
entity2.SetTag<TAG_CARD_SET>(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET,
    entity.GetWatermarkCardSetOverride());
```

为"手牌中创建"的历史记录生成合成实体，从源实体复制品质（含回退逻辑）。

#### HistoryManager.cs — `CreateFakeEntity()`（行：90-111）

```csharp
global::Entity entity2 = new global::Entity();
EntityDef entityDef = DefLoader.Get().GetEntityDef(cardId);
entity2.InitCard();
entity2.ReplaceTags(entityDef.GetTags());
entity2.LoadCard(cardId, null, false);
entity2.SetTag(GAME_TAG.CONTROLLER, entity.GetControllerId());
entity2.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);
entity2.SetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM, entity.GetPremiumType());
entity2.SetTag<TAG_CARD_SET>(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET,
    entity.GetWatermarkCardSetOverride());
if (cardId == "TTN_724t")
{
    entity2.SetTag(GAME_TAG.COST, entity.GetDefCost());
}
```

Fake 实体（历史 tile 中展示的虚拟卡牌）从源实体复制品质。

#### HistoryManager.cs — `CreateFakeHiddenEntity()`（行：114-124）

```csharp
global::Entity entity = new global::Entity();
entity.InitCard();
entity.LoadCard(cardId, null, false);
entity.SetTag(GAME_TAG.CONTROLLER,
    GameState.Get().GetOpposingPlayer().GetEntityId());
entity.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);
entity.SetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM, TAG_PREMIUM.NORMAL);
```

隐藏的手牌实体（对手视角占位）始终设为 NORMAL 品质。

#### HistoryManager.cs — `CreateForgeTransformedEntity()`（行：127-153）

```csharp
global::Entity entity2 = new global::Entity();
EntityDef entityDef = DefLoader.Get().GetEntityDef(text);
entity2.InitCard();
entity2.ReplaceTags(entityDef.GetTags());
entity2.LoadCard(text, null, false);
entity2.SetTag(GAME_TAG.CONTROLLER, entity.GetControllerId());
entity2.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);
entity2.SetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM, entity.GetPremiumType());
entity2.SetTag<TAG_CARD_SET>(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET,
    entity.GetWatermarkCardSetOverride());
```

锻造变形后实体从源实体复制品质。

#### HistoryManager.cs — `CreateSecretDeathrattleEntity()`（行：156-178）

```csharp
global::Entity entity2 = new global::Entity();
EntityDef entityDef = DefLoader.Get().GetEntityDef(text);
entity2.InitCard();
entity2.ReplaceTags(entityDef.GetTags());
entity2.LoadCard(text, null, false);
entity2.SetTag(GAME_TAG.CONTROLLER, entity.GetControllerId());
entity2.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);
entity2.SetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM, entity.GetPremiumType());
entity2.SetTag<TAG_CARD_SET>(GAME_TAG.WATERMARK_OVERRIDE_CARD_SET,
    entity.GetWatermarkCardSetOverride());
```

秘密亡语实体从源实体复制品质。

### 佣兵模式

#### LettuceMissionEntity.cs — 钻石佣兵表情筛选（行：1569-1593）

```csharp
List<Card> list = new List<Card>();
list.AddRange(GameState.Get().GetFriendlySidePlayer().GetBattlefieldZone().GetCards());
list.AddRange(GameState.Get().GetOpposingSidePlayer().GetBattlefieldZone().GetCards());
List<Card> list2 = new List<Card>();
List<Card> list3 = new List<Card>();
foreach (Card card2 in list)
{
    if (!(card2 == null))
    {
        global::Entity entity = card2.GetEntity();
        if (entity.IsMercenary()
            && entity.GetTag<TAG_PREMIUM>(GAME_TAG.PREMIUM) == TAG_PREMIUM.DIAMOND
            && card2.GetEmoteEntry(emoteType, false) != null
            && (emoteType != EmoteType.START
                || card2.GetEmoteEntry(EmoteType.MIRROR_START, false) != null))
        {
            int teamId = card2.GetController().GetTeamId();
            if (teams.Contains(teamId))
            {
                if (card2.GetEntity().IsControlledByFriendlySidePlayer())
                {
                    list2.Add(card2);
                }
                else
                {
                    list3.Add(card2);
                }
            }
        }
    }
}
```

佣兵模式中，只有 DIAMOND 品质的佣兵才筛选进可选表情列表。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HAS_DIAMOND_QUALITY | 1932 | `GetPremiumType()` 回退逻辑守卫——DIAMOND 请求但无此 tag 时回退到 SIGNATURE |
| HAS_SIGNATURE_QUALITY | 2589 | `GetPremiumType()` 回退逻辑守卫——SIGNATURE 请求但无此 tag 时回退到 GOLDEN |
| CARDTYPE | 202 | `ShouldUpdateActorOnChangeEntity` 中与 PREMIUM 并列的 Actor 重建触发条件 |
| WATERMARK_OVERRIDE_CARD_SET | 1517 | HistoryManager 五处创建合成实体时与 PREMIUM 一同从源实体复制 |

## 值语义

**类型**：枚举（TAG_PREMIUM）

| 值 | 枚举 | 含义 |
|----|------|------|
| 0 | NORMAL | 普通品质 |
| 1 | GOLDEN | 金色品质 |
| 2 | DIAMOND | 钻石品质（专属入场法术、卡框） |
| 3 | SIGNATURE | 签名品质（专属卡框、tooltip 面板；强制展示手牌 tooltip） |
