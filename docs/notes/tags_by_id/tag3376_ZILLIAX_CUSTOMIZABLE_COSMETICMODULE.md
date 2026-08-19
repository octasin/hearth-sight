# ZILLIAX_CUSTOMIZABLE_COSMETICMODULE (3376)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 5 files, 16 call sites
> `_query_dbf_tag.py` -> 8 records (CARD_TAG.json) | `_query_card_tag.py` -> 8 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记一张卡牌为 Zilliax Deluxe 3000 自定义系统的**外观模块**（Cosmetic Module）。Zilliax Deluxe 3000 是炉石中一张可自定义的传说卡牌——玩家选择 2 个功能模块 + 1 个外观模块组合成完整卡牌。此 tag 与 `ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE`（3377）配对使用：外观模块决定卡牌在构筑预览中的 CardId（从而控制视觉呈现，从名称和代码角色推断，外观模块影响卡牌形象、边框等视觉效果），功能模块影响游戏机制。

客户端的消费分布在上层（身份识别）和下层（构筑/收藏 UI）两个层面：

**身份识别层**（`GameUtils`）：
- `IsZilliaxCard()`：检查 cosmetic（3376）或 functional（3377）或 saved_version（3477）三者任一，判断实体是否为 Zilliax 相关卡牌
- `IsZilliaxModule()`：检查 cosmetic 或 functional 二者任一，判断实体是否为 Zilliax 模块

**构筑/收藏 UI 层**（`ZilliaxSideboardDeck`、`ZilliaxDeckSideboardTray`、`DeckTrayCardListContent`、`ShopCardList`）：
- 槽位有效性检查（`IsValidSlot`）：接受 cosmetic 或 functional 任一
- 无效卡牌计数（`GetTotalInvalidCardCount`）：非模块卡牌计入错误计数
- 添加/移除卡牌时区分 functional 和 cosmetic 以实施不同逻辑（functional 上限 2，cosmetic 上限 1）
- 构建动态 Zilliax 预览（`UpdateZilliaxPreview`）：cosmetic 模块决定卡牌外观（CardDef），functional 模块决定属性（费用/攻击/生命）
- 套牌列表过滤（`DeckTrayCardListContent`）：cosmetic 模块排除在普通卡牌计数外
- 商店展示过滤（`ShopCardList`）：cosmetic 模块作为侧边栏子卡牌，不直接展示在商店列表中

写入方推测在 `ZilliaxDeckSideboardTray.BuildSavedZilliaxVersions()` 中通过 `SetTags` 清零，但客户端主要读取而非写入。dbf 中的静态配置是值的主要来源。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——8 张卡牌带有此 tag，值均为 1（布尔）。这些卡牌对应可选的 Zilliax 外观模块。

### 生命周期

卡牌在 dbf 中静态配置。客户端在套牌构筑全流程中读取——身份判断、槽位管理、模块区分、预览构建。对局中通过 EntityDef 携带，不会动态变化。

## 代码引用

### 身份识别

#### GameUtils.cs — `IsZilliaxCard()`（行：3711-3714）

```csharp
public static bool IsZilliaxCard(EntityDef entityDef)
{
    return entityDef != null && (entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE) || entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE) || entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_SAVED_VERSION));
}
```

判断实体是否为任何 Zilliax 相关卡牌（模块或已保存的完整版本）。三条件 OR。

#### GameUtils.cs — `IsZilliaxModule()`（行：3717-3720）

```csharp
public static bool IsZilliaxModule(EntityDef entityDef)
{
    return entityDef != null && (entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE) || entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE));
}
```

比 `IsZilliaxCard()` 更窄：仅判断是否为模块（排除已保存版本）。两条件 OR。

### 套牌侧栏管理

#### ZilliaxSideboardDeck.cs — `IsValidSlot()`（行：83-87）

```csharp
public override bool IsValidSlot(CollectionDeckSlot slot, bool ignoreOwnership = false, bool ignoreGameplayEvent = false, bool enforceRemainingDeckRuleset = false, FormatType? formatTypeToValidateAgainst = null)
{
    EntityDef entityDef = slot.GetEntityDef();
    return entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE) || entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE);
}
```

侧栏槽位有效性：接受 cosmetic 或 functional 任一。非模块卡牌不能放入 Zilliax 侧栏。

#### ZilliaxSideboardDeck.cs — `GetTotalInvalidCardCount()`（行：90-102）

```csharp
public override int GetTotalInvalidCardCount(FormatType? formatTypeToValidateAgainst = null, bool includeInvalidRuneCards = false)
{
    int num = 0;
    foreach (CollectionDeckSlot collectionDeckSlot in base.GetSlots())
    {
        EntityDef entityDef = collectionDeckSlot.GetEntityDef();
        if (!entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE) && !entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE))
        {
            num++;
        }
    }
    return num;
}
```

遍历侧栏所有槽位，对不携带任一模块 tag 的卡牌计为无效。

#### ZilliaxSideboardDeck.cs — `AddCard()`（行：111-170）

```csharp
public override bool AddCard(string cardID, TAG_PREMIUM premium, bool allowInvalid = false, EntityDef entityDef = null, params DeckRule.RuleType[] ignoreRules)
{
    EntityDef cardToAddEntityDef = entityDef ?? DefLoader.Get().GetEntityDef(cardID);
    bool flag = cardToAddEntityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE);
    bool flag2 = cardToAddEntityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE);
    if (GameUtils.IsSavedZilliaxVersion(cardToAddEntityDef))
    {
        AlertPopup.PopupInfo popupInfo = new AlertPopup.PopupInfo();
        popupInfo.m_headerText = GameStrings.Get("GLUE_DECK_TRAY_SAVED_ZILLIAX_PROMPT_TITLE");
        popupInfo.m_text = GameStrings.Get("GLUE_DECK_TRAY_SAVED_ZILLIAX_PROMPT_DESC");
        popupInfo.m_iconSet = AlertPopup.PopupInfo.IconSet.Default;
        popupInfo.m_responseDisplay = AlertPopup.ResponseDisplay.CONFIRM_CANCEL;
        popupInfo.m_confirmText = GameStrings.Get("GLUE_COLLECTION_DECK_COMPLETE_POPUP_CONFIRM");
        popupInfo.m_cancelText = GameStrings.Get("GLUE_COLLECTION_DECK_COMPLETE_POPUP_CANCEL");
        popupInfo.m_responseCallback = delegate(AlertPopup.Response response, object userData)
        {
            if (response == AlertPopup.Response.CONFIRM)
            {
                CollectionDeckTray collectionDeckTray = CollectionDeckTray.Get();
                collectionDeckTray.GetCurrentDeckContext().RemoveAllCards();
                collectionDeckTray.AddCard(DefLoader.Get().GetEntityDef(cardToAddEntityDef.GetTag(GAME_TAG.MODULAR_ENTITY_PART_1), true), premium, false, null, Array.Empty<DeckRule.RuleType>());
                collectionDeckTray.AddCard(DefLoader.Get().GetEntityDef(cardToAddEntityDef.GetTag(GAME_TAG.MODULAR_ENTITY_PART_2), true), premium, false, null, Array.Empty<DeckRule.RuleType>());
                collectionDeckTray.AddCard(DefLoader.Get().GetEntityDef(cardToAddEntityDef.GetCardId()), premium, false, null, Array.Empty<DeckRule.RuleType>());
                Action onSavedZilliaxVersionLoaded = this.OnSavedZilliaxVersionLoaded;
                if (onSavedZilliaxVersionLoaded == null)
                {
                    return;
                }
                onSavedZilliaxVersionLoaded();
            }
        };
        DialogManager.Get().ShowPopup(popupInfo);
        return false;
    }
    if (!flag && !flag2)
    {
        Debug.LogWarning("ZilliaxSideboardDeck.AddCard: Failed to add card. $" + cardID + " is missing both the ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE tag and the ZILLIAX_CUSTOMIZABLE_COSMETICMODULE tag, all cards added to a ZilliaxSideboardDeck must include one of these tags");
        return false;
    }
    List<CollectionDeckSlot> slots = base.GetSlots();
    int num = 0;
    int num2 = 0;
    string text = "";
    foreach (CollectionDeckSlot collectionDeckSlot in slots)
    {
        EntityDef entityDef2 = collectionDeckSlot.GetEntityDef();
        if (entityDef2.GetCardId() == cardID)
        {
            return false;
        }
        if (entityDef2.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE))
        {
            num += collectionDeckSlot.Count;
        }
        if (entityDef2.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE))
        {
            text = entityDef2.GetCardId();
            num2 += collectionDeckSlot.Count;
        }
    }
    if (flag && num >= 2)
    {
        GameplayErrorManager.Get().DisplayMessage(GameStrings.Get("GLUE_ZILLIAX_SIDEBOARD_FULL"));
        return false;
    }
    if (flag2 && num2 >= 1)
    {
        if (cardID == text)
        {
            return false;
        }
        if (this.RemoveCard(text, premium, true, false, true))
        {
            num2--;
        }
    }
```

核心添加逻辑。`flag` 标记 functional 模块，`flag2` 标记 cosmetic 模块。两者都不带则拒绝（需要至少一个模块 tag）。functional 上限 2 个，cosmetic 上限 1 个——已满时旧 cosmetic 被替换。已保存版本的 Zilliax 触发了加载已有配置的流程（通过 MODULAR_ENTITY_PART_1/2）。

#### ZilliaxSideboardDeck.cs — `RemoveCard()`（行：214-243）

```csharp
public override bool RemoveCard(string cardID, TAG_PREMIUM premium, bool valid, bool enforceRemainingDeckRuleset, bool reconcileOwnership = true)
{
    bool flag = base.RemoveCard(cardID, premium, valid, enforceRemainingDeckRuleset, reconcileOwnership);
    if (flag)
    {
        EntityDef entityDef = DefLoader.Get().GetEntityDef(cardID);
        bool flag2 = entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE);
        bool flag3 = entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE);
        if (flag2)
        {
            ZilliaxDeckSideboardDataModel zilliaxDataModel = this.ZilliaxDataModel;
            int num = zilliaxDataModel.FunctionalModuleCardCount - 1;
            zilliaxDataModel.FunctionalModuleCardCount = num;
        }
        if (flag3)
        {
            ZilliaxDeckSideboardDataModel2 zilliaxDataModel2 = this.ZilliaxDataModel;
            int num = zilliaxDataModel2.CosmeticModuleCardCount - 1;
            zilliaxDataModel2.CosmeticModuleCardCount = num;
        }
        this.UpdateZilliaxDataModel(this.ZilliaxDataModel.FunctionalModuleCardCount, this.ZilliaxDataModel.CosmeticModuleCardCount, true);
        Action<ZilliaxSideboardDeck, EntityDef> onZilliaxSideboardModuleRemoved = this.OnZilliaxSideboardModuleRemoved;
        if (onZilliaxSideboardModuleRemoved == null)
        {
            return flag;
        }
        onZilliaxSideboardModuleRemoved(this, entityDef);
    }
    return flag;
}
```

移除时根据模块类型递减对应计数器（functional 或 cosmetic），然后更新数据模型。

#### ZilliaxSideboardDeck.cs — `GetCosmeticModuleCollectionDeckSlot()`（行：246-256）

```csharp
public CollectionDeckSlot GetCosmeticModuleCollectionDeckSlot()
{
    foreach (CollectionDeckSlot collectionDeckSlot in base.GetSlots())
    {
        if (collectionDeckSlot.GetEntityDef().HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE))
        {
            return collectionDeckSlot;
        }
    }
    return null;
}
```

遍历侧栏槽位，返回第一个（也是唯一的）cosmetic 模块槽位。

#### ZilliaxSideboardDeck.cs — `UpdateZilliaxPreview()`（行：343-401）

```csharp
private void UpdateZilliaxPreview()
{
    List<EntityDef> list = new List<EntityDef>(2);
    EntityDef entityDef = null;
    foreach (CollectionDeckSlot collectionDeckSlot in base.GetSlots())
    {
        EntityDef entityDef2 = collectionDeckSlot.GetEntityDef();
        if (entityDef2.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE))
        {
            entityDef = entityDef2;
        }
        else if (entityDef2.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE))
        {
            list.Add(entityDef2);
        }
    }
    if (entityDef == null)
    {
        this.ZilliaxDataModel.ZilliaxPreviewCard.CardId = "";
        this.ZilliaxDataModel.ZilliaxPreviewCard.Premium = TAG_PREMIUM.NORMAL;
    }
    else
    {
        this.ZilliaxDataModel.ZilliaxPreviewCard.CardId = entityDef.GetCardId();
        this.ZilliaxDataModel.ZilliaxPreviewCard.Premium = base.DataModel.Premium;
    }
    int num = 0;
    int num2 = 0;
    int num3 = 0;
    foreach (EntityDef entityDef3 in list)
    {
        num += entityDef3.GetCost();
        num2 += entityDef3.GetATK();
        num3 += entityDef3.GetHealth();
    }
    this.ZilliaxDataModel.ZilliaxPreviewCard.Mana = num;
    this.ZilliaxDataModel.ZilliaxPreviewCard.Attack = num2;
    this.ZilliaxDataModel.ZilliaxPreviewCard.Health = num3;
    Map<GAME_TAG, int> map = new Map<GAME_TAG, int>();
    map[GAME_TAG.COST] = num;
    map[GAME_TAG.ATK] = num2;
    map[GAME_TAG.HEALTH] = num3;
    map[GAME_TAG.HIDE_STATS] = 0;
    map[GAME_TAG.HIDE_COST] = 0;
    map[GAME_TAG.HIDE_ATTACK_NUMBER] = 0;
    map[GAME_TAG.HIDE_HEALTH_NUMBER] = 0;
    map[GAME_TAG.MODULAR_ENTITY_PART_1] = ((list.Count > 0) ? GameUtils.TranslateCardIdToDbId(list[0].GetCardId(), false) : 0);
    map[GAME_TAG.MODULAR_ENTITY_PART_2] = ((list.Count > 1) ? GameUtils.TranslateCardIdToDbId(list[1].GetCardId(), false) : 0);
    map[GAME_TAG.CLASS] = 12;
    this.DynamicZilliaxDef.SetTags(map);
    string cardText = this.m_zilliaxCardTextBuilder.BuildCardTextInHand(this.DynamicZilliaxDef);
    this.ZilliaxDataModel.ZilliaxPreviewCard.CardText = cardText;
    Action<ZilliaxSideboardDeck> onDynamicZilliaxDefUpdated = this.OnDynamicZilliaxDefUpdated;
    if (onDynamicZilliaxDefUpdated == null)
    {
        return;
    }
    onDynamicZilliaxDefUpdated(this);
}
```

构建 Zilliax 动态预览的关键方法。遍历槽位收集：cosmetic 模块决定 CardId（外观），functional 模块决定属性值（费用/攻击/生命）。将属性聚合到 `DynamicZilliaxDef` 中，用 `ZILLIAX_DELUXE_3000` 类型的 `CardTextBuilder` 生成卡牌描述文本。

#### ZilliaxSideboardDeck.cs — `InitCardCount()`（行：404-423）

```csharp
public override void InitCardCount()
{
    base.InitCardCount();
    List<CollectionDeckSlot> slots = base.GetSlots();
    int num = 0;
    int num2 = 0;
    foreach (CollectionDeckSlot collectionDeckSlot in slots)
    {
        EntityDef entityDef = collectionDeckSlot.GetEntityDef();
        if (entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE))
        {
            num += collectionDeckSlot.Count;
        }
        if (entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE))
        {
            num2 += collectionDeckSlot.Count;
        }
    }
    this.UpdateZilliaxDataModel(num, num2, false);
}
```

初始化时统计 functional 和 cosmetic 模块数量，更新数据模型。

### 侧栏托盘 UI

#### ZilliaxDeckSideboardTray.cs — `BuildSavedZilliaxVersions()`（行：222-272）

```csharp
private void BuildSavedZilliaxVersions()
{
    if (this.m_savedZilliaxResponse != null)
    {
        this.m_savedZilliaxVersions.Clear();
        EntityDef[] array = new EntityDef[2];
        DefLoader defLoader = DefLoader.Get();
        TAG_PREMIUM premium = this.m_zilliaxSideboardDeck.DataModel.Premium;
        foreach (CustomizedCard customizedCard in this.m_savedZilliaxResponse.Cards)
        {
            string cardId = GameUtils.TranslateDbIdToCardId(customizedCard.PortraitCardId, false);
            CardDbfRecord cardRecord = GameDbf.GetIndex().GetCardRecord(cardId);
            EntityDef entityDef = defLoader.GetEntityDef(customizedCard.PortraitCardId, true).Clone();
            array[0] = defLoader.GetEntityDef(customizedCard.ModuleCardId1, true);
            array[1] = defLoader.GetEntityDef(customizedCard.ModuleCardId2, true);
            int num = 0;
            int num2 = 0;
            int num3 = 0;
            Map<GAME_TAG, int> map = new Map<GAME_TAG, int>();
            foreach (EntityDef entityDef2 in array)
            {
                num += entityDef2.GetCost();
                num2 += entityDef2.GetATK();
                num3 += entityDef2.GetHealth();
                foreach (KeyValuePair<int, int> keyValuePair in entityDef2.GetTags().GetMap())
                {
                    map[(GAME_TAG)keyValuePair.Key] = keyValuePair.Value;
                }
            }
            map[GAME_TAG.COST] = num;
            map[GAME_TAG.ATK] = num2;
            map[GAME_TAG.HEALTH] = num3;
            map[GAME_TAG.HIDE_STATS] = 0;
            map[GAME_TAG.HIDE_COST] = 0;
            map[GAME_TAG.HIDE_ATTACK_NUMBER] = 0;
            map[GAME_TAG.HIDE_HEALTH_NUMBER] = 0;
            map[GAME_TAG.MODULAR_ENTITY_PART_1] = customizedCard.ModuleCardId1;
            map[GAME_TAG.MODULAR_ENTITY_PART_2] = customizedCard.ModuleCardId2;
            map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE] = 0;
            map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE] = 0;
            map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE] = 0;
            map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE] = 0;
            map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_SAVED_VERSION] = 1;
            map[GAME_TAG.CLASS] = 12;
            entityDef.SetTags(map);
            this.m_zilliaxCardTextBuilder.BuildCardTextInHand(entityDef);
            CollectibleCard item = new CollectibleCard(cardRecord, entityDef, premium);
            this.m_savedZilliaxVersions.Add(item);
        }
    }
}
```

从服务器获取已保存的 Zilliax 版本并构建客户端展示。关键操作：清零 cosmetic 和 functional module tag（设为 0），清零 linked tag，设置 SAVED_VERSION = 1。这意味着已保存的完整 Zilliax 不再被视为单独的模块，而是完整的卡牌实体。写入方在此方法中以 SetTags 清零模块 tag。

#### ZilliaxDeckSideboardTray.cs — `OnZilliaxModuleAdded()`（行：297-309）

```csharp
private void OnZilliaxModuleAdded(ZilliaxSideboardDeck sideboardDeck, EntityDef entityDef)
{
    this.HideCurrentTooltip(entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE));
    if (this.m_currentStep == ZilliaxDeckSideboardTray.FTUEStep.MODULE && entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE))
    {
        this.SetCurrentFTUEStep(ZilliaxDeckSideboardTray.FTUEStep.PREVIEW);
        return;
    }
    if (this.m_currentStep == ZilliaxDeckSideboardTray.FTUEStep.PREVIEW && sideboardDeck.ZilliaxDataModel.FunctionalModuleCardCount >= 2)
    {
        this.SetCurrentFTUEStep(ZilliaxDeckSideboardTray.FTUEStep.PORTRAIT);
    }
}
```

FTUE（首次用户体验）引导逻辑。添加模块时：如果是 cosmetic 模块则隐藏提示（参数控制）；如果是 functional 模块则推进 FTUE 步骤到 PREVIEW；两个 functional 都添加后推进到 PORTRAIT。

#### ZilliaxDeckSideboardTray.cs — `OnZilliaxModuleChangedCallback()`（行：318-332）

```csharp
private void OnZilliaxModuleChangedCallback(ZilliaxSideboardDeck sideboardDeck, EntityDef entityDef)
{
    sideboardDeck.ZilliaxDataModel.DoesZilliaxMatchStart = this.DoesCurrentZilliaxFunctionalModulesMatchStartingZilliax();
    sideboardDeck.ZilliaxDataModel.DoesZilliaxMatchASavedVersion = this.DoesCurrentZilliaxFunctionalModulesMatchAnySavedZilliax();
    if (entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE) && this.m_newCosmeticModuleVC != null)
    {
        foreach (VisualController visualController in this.m_savedVersionLoadedVC.GetComponents<VisualController>())
        {
            if (visualController.HasState("CHANGE_PORTRAIT"))
            {
                visualController.SetState("CHANGE_PORTRAIT");
            }
        }
    }
}
```

模块变更回调。更新数据模型中"是否匹配初始版本"和"是否匹配已保存版本"标记。如果是 cosmetic 模块变更，触发 "CHANGE_PORTRAIT" 视觉状态更新。

#### ZilliaxDeckSideboardTray.cs — `StartDragWithActor()`（行：450-474）

```csharp
public override void StartDragWithActor(Actor actor, CollectionUtils.ViewMode viewMode, bool showVisual = true, CollectionDeckSlot slot = null)
{
    this.m_currentDragSource = "";
    if (slot == null)
    {
        this.m_currentDragSource = "collection";
    }
    else
    {
        EntityDef entityDef = slot.GetEntityDef();
        if (entityDef != null)
        {
            this.m_currentDragSource = (entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE) ? "portrait" : "decktray");
        }
    }
    this.m_isDragging = true;
    this.m_zilliaxSideboardDeck.ZilliaxDataModel.DraggingSource = this.m_currentDragSource;
    this.m_zilliaxSideboardDeck.ZilliaxDataModel.IsDragging = this.m_isDragging;
    Action onInteractableElementClicked = this.OnInteractableElementClicked;
    if (onInteractableElementClicked == null)
    {
        return;
    }
    onInteractableElementClicked();
}
```

拖拽源识别：cosmetic 模块的拖拽源标记为 "portrait"（外观区），其他模块标记为 "decktray"（套牌区）。这影响 UI 拖拽行为。

### 套牌列表展示

#### DeckTrayCardListContent.cs — `UpdateCardList()`（行：814-817）

```csharp
EntityDef entityDef2 = collectionDeckSlot2.GetEntityDef();
if (entityDef2 == null || !entityDef2.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE))
{
    num += collectionDeckSlot2.Count;
    DeckTrayDeckTileVisual orAddCardTileVisual = this.GetOrAddCardTileVisual(num2, cardTiles);
```

在套牌卡牌列表中，cosmetic 模块被排除在普通卡牌计数 (`num`) 之外——它不占用一般卡牌槽位，有其独立的展示逻辑。

### 商店展示

#### ShopCardList.cs — 商店列表组装（行：62-74）

```csharp
List<SideboardCardDbfRecord> sideboardCards = card.SideboardCards;
if (sideboardCards.Count > 0)
{
    int num = list.FindIndex((CardTileDataModel dataModel) => GameUtils.TranslateCardIdToDbId(dataModel.CardId, false) == card.CardRecord.ID);
    List<CardTileDataModel> list2 = new List<CardTileDataModel>(sideboardCards.Count);
    foreach (SideboardCardDbfRecord sideboardCardDbfRecord in sideboardCards)
    {
        string cardId = GameUtils.TranslateDbIdToCardId(sideboardCardDbfRecord.SideboardCardId, false);
        if (!loader.GetEntityDef(cardId).HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE))
        {
            list2.Add(new CardTileDataModel
            {
                CardId = cardId,
                Premium = TAG_PREMIUM.NORMAL
            });
        }
    }
    list.InsertRange(num + 1, list2);
}
```

商店列表中，Zilliax 的侧边栏子卡牌通过 `SideboardCards` 关联展示。但 **cosmetic 模块被明确排除**——只有非 cosmetic 的侧边栏卡牌（即 functional 模块）出现在商店列表中。cosmetic 模块的展示方式由其他 UI 路径处理。

### GAME_TAG.cs — 枚举定义（行：2123）

```csharp
ZILLIAX_CUSTOMIZABLE_COSMETICMODULE = 3376,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE | 3377 | 配对 tag——功能模块。大量代码将两者并列检查（OR 条件）。GAME_TAG.cs 行 2125 |
| ZILLIAX_CUSTOMIZABLE_SAVED_VERSION | 3477 | 在 `IsZilliaxCard()` 中并列检查；`BuildSavedZilliaxVersions()` 中设为 1 标记完整版本。GAME_TAG.cs 行 2131 |
| ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE | 3450 | `BuildSavedZilliaxVersions()` 中随 cosmetic 一起清零。推测用于模块与完整卡牌的链接关系。GAME_TAG.cs 行 2127 |
| ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE | 3470 | `BuildSavedZilliaxVersions()` 中随 functional 一起清零。推测用于模块与完整卡牌的链接关系。GAME_TAG.cs 行 2129 |
| MODULAR_ENTITY_PART_1 | 471 | 已保存版本中记录第一个功能模块的 dbf ID。`AddCard()` 加载已保存版本时读取。GAME_TAG.cs 行 611 |
| MODULAR_ENTITY_PART_2 | 472 | 已保存版本中记录第二个功能模块的 dbf ID。GAME_TAG.cs 行 613 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非 Zilliax 外观模块 |
| 1 | 是 Zilliax 外观模块（Cosmetic Module） |

### dbf 记录

8 张卡牌在 CARD_TAG 中配置此 tag，值均为 1。卡牌 ID: 110440-110446 + 112530。均为 Zilliax 外观模块选项（从代码上下文推断）。
