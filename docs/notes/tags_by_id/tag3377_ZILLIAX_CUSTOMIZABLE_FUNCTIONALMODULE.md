# ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE (3377)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 5 files, 15 call sites
> `_query_dbf_tag.py` -> 8 records (CARD_TAG.json) | `_query_card_tag.py` -> 8 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记一张卡牌为 Zilliax Deluxe 3000 自定义系统的**功能模块**（Functional Module）。与 `ZILLIAX_CUSTOMIZABLE_COSMETICMODULE`（3376）配对——功能模块影响游戏机制（客户端代码可验证费用/攻击/生命值的聚合；关键词和效果的影响从名称推断），外观模块影响视觉呈现。玩家选择 2 个功能模块 + 1 个外观模块组合成完整 Zilliax 卡牌。

客户端消费分布在四个层面（部分与 3376 共享路径）：

1. **身份识别**（`GameUtils`）：`IsZilliaxCard()` 和 `IsZilliaxModule()` 将 functional 和 cosmetic 视为等价（OR 条件），两个 tag 共享这两个方法
2. **收藏/构筑 UI**（`ZilliaxSideboardDeck`、`ZilliaxDeckSideboardTray`）：侧栏管理逻辑——槽位有效性、无效卡牌计数、添加/移除区分、预览构建。functional 模块上限 2 个，其属性（费用/攻击/生命）被聚合到动态预览中
3. **收藏页管理**（`CollectionPageManager`）：`AssembleZilliaxModulesPage()` 以 functional module tag 过滤卡牌列表——只用 3377 查询 dbf 中的功能模块记录来组装模块选择页面
4. **收藏卡牌视觉**（`CollectionCardVisual`）：检测 functional module 以决定收藏中卡牌的锁定状态——如果 functional 模块已在侧栏中，标记为 MAX_COPIES_IN_DECK 锁定

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——8 张卡牌带有此 tag，值均为 1（布尔）。这些卡牌对应可选的 Zilliax 功能模块。

### 生命周期

卡牌在 dbf 中静态配置。客户端在套牌构筑全流程中读取——身份判断、模块选择页面组装、槽位管理、预览计算、视觉锁定。

## 代码引用

### 身份识别

#### GameUtils.cs — `IsZilliaxCard()`（行：3711-3714）

```csharp
public static bool IsZilliaxCard(EntityDef entityDef)
{
    return entityDef != null && (entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE) || entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE) || entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_SAVED_VERSION));
}
```

判断实体是否为任何 Zilliax 相关卡牌。与 3376 共享此方法（OR 条件）。

#### GameUtils.cs — `IsZilliaxModule()`（行：3717-3720）

```csharp
public static bool IsZilliaxModule(EntityDef entityDef)
{
    return entityDef != null && (entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE) || entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE));
}
```

判断实体是否为 Zilliax 模块。与 3376 共享此方法。

### 套牌侧栏管理

#### ZilliaxSideboardDeck.cs — `IsValidSlot()`（行：83-87）

```csharp
public override bool IsValidSlot(CollectionDeckSlot slot, bool ignoreOwnership = false, bool ignoreGameplayEvent = false, bool enforceRemainingDeckRuleset = false, FormatType? formatTypeToValidateAgainst = null)
{
    EntityDef entityDef = slot.GetEntityDef();
    return entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE) || entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE);
}
```

侧栏槽位有效性：接受 functional 或 cosmetic 任一。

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

不携带任一模块 tag 的卡牌计为无效。与 3376 共享。

#### ZilliaxSideboardDeck.cs — `AddCard()`（行：111-176）

```csharp
public override bool AddCard(string cardID, TAG_PREMIUM premium, bool allowInvalid = false, EntityDef entityDef = null, params DeckRule.RuleType[] ignoreRules)
{
    EntityDef cardToAddEntityDef = entityDef ?? DefLoader.Get().GetEntityDef(cardID);
    bool flag = cardToAddEntityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE);
    bool flag2 = cardToAddEntityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE);
    // ... 已保存版本检查 ...
    if (!flag && !flag2)
    {
        Debug.LogWarning("ZilliaxSideboardDeck.AddCard: Failed to add card. $" + cardID + " is missing both the ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE tag and the ZILLIAX_CUSTOMIZABLE_COSMETICMODULE tag, all cards added to a ZilliaxSideboardDeck must include one of these tags");
        return false;
    }
    // ... 遍历现有槽位统计 ...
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

`flag`（functional）和 `flag2`（cosmetic）通过检查对应 tag 区分模块类型。functional 上限 2 个，满时提示 "ZILLIAX_SIDEBOARD_FULL"。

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
            ZilliaxDeckSideboardDataModel zilliaxDataModel2 = this.ZilliaxDataModel;
            int num = zilliaxDataModel2.CosmeticModuleCardCount - 1;
            zilliaxDataModel2.CosmeticModuleCardCount = num;
        }
        this.UpdateZilliaxDataModel(this.ZilliaxDataModel.FunctionalModuleCardCount, this.ZilliaxDataModel.CosmeticModuleCardCount, true);
```

移除卡牌时根据 tag 类型递减对应计数器。

#### ZilliaxSideboardDeck.cs — `GetFunctionalModules()`（行：313-328）

```csharp
public List<int> GetFunctionalModules()
{
    List<CollectionDeckSlot> slots = base.GetSlots();
    int count = slots.Count;
    List<int> list = new List<int>(count);
    for (int i = 0; i < count; i++)
    {
        EntityDef entityDef = slots[i].GetEntityDef();
        if (entityDef != null && entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE))
        {
            int item = GameUtils.TranslateCardIdToDbId(slots[i].CardID, false);
            list.Add(item);
        }
    }
    return list;
}
```

遍历侧栏槽位，收集所有 functional 模块的 dbf ID 并返回列表。用于与已保存版本和初始版本做比较。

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
    // ... cosmetic 模块决定 CardId ...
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
```

functional 模块的属性（费用、攻击、生命）被聚合到动态预览中。多个 functional 模块的属性求和。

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

初始化时按 tag 类型统计模块数量。

### 侧栏托盘 UI

#### ZilliaxDeckSideboardTray.cs — `BuildSavedZilliaxVersions()`（行：222-272）

```csharp
private void BuildSavedZilliaxVersions()
{
    // ...
    map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE] = 0;
    map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_COSMETICMODULE] = 0;
    map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE] = 0;
    map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE] = 0;
    map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_SAVED_VERSION] = 1;
    map[GAME_TAG.CLASS] = 12;
    entityDef.SetTags(map);
```

构建已保存的 Zilliax 版本时，将 functional 和 cosmetic 模块 tag 清零，设为 SAVED_VERSION = 1。已保存版本不再携带独立的模块 tag。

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

FTUE 引导：functional 模块的添加推进引导步骤。首个 functional 从 MODULE 到 PREVIEW，两个 functional 满后到 PORTRAIT。

#### ZilliaxDeckSideboardTray.cs — `UpdateCurrentPageCardLocks()`（行：621-642）

```csharp
public override bool UpdateCurrentPageCardLocks(IEnumerable<CollectionCardVisual> collectionCardVisuals)
{
    foreach (CollectionCardVisual collectionCardVisual in collectionCardVisuals)
    {
        CollectionCardVisual.LockType lockType = CollectionCardVisual.LockType.NONE;
        Actor actor = collectionCardVisual.GetActor();
        if (actor != null)
        {
            EntityDef entityDef = actor.GetEntityDef();
            if (GameUtils.IsBannedBySideBoardDenylist(this.m_zilliaxSideboardDeck, entityDef.GetCardId()))
            {
                lockType = CollectionCardVisual.LockType.BANNED;
            }
            else if (entityDef.HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE) && this.m_zilliaxSideboardDeck.GetCardIdCount(collectionCardVisual.CardId, true, true) > 0)
            {
                lockType = CollectionCardVisual.LockType.MAX_COPIES_IN_DECK;
            }
        }
        collectionCardVisual.ShowLock(lockType, GameStrings.Get("GLUE_COLLECTION_LOCK_ZILLIAX_MODULE_USED"), true, null);
    }
    return true;
}
```

收藏页面卡牌锁定逻辑。functional 模块如果在侧栏中已存在（`GetCardIdCount > 0`），则在卡牌收藏页面显示 MAX_COPIES_IN_DECK 锁定，防止重复添加同一 functional 模块。

### 收藏卡牌视觉

#### CollectionCardVisual.cs — 视觉状态（行：877-880）

```csharp
if (preferredActor.GetEntityDef().HasTag(GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE))
{
    return true;
}
```

在收藏视觉状态判断中，如果演员（Actor）的 EntityDef 带有 functional module tag，返回 true 表示应展示特定视觉状态（此代码出现在一个返回 `bool` 的判断流程中，具体上下文是决定是否展示特殊收藏视觉）。

### 收藏页管理

#### CollectionPageManager.cs — `AssembleZilliaxModulesPage()`（行：1952-1966）

```csharp
protected void AssembleZilliaxModulesPage(BookPageManager.TransitionReadyCallbackData transitionReadyCallbackData, bool useCurrentPageNum)
{
    int maxCardsPerPage = CollectiblePageDisplay.GetMaxCardsPerPage();
    int num = useCurrentPageNum ? this.m_currentPageNum : 1;
    TAG_PREMIUM premium = CollectionManager.Get().GetEditedDeck().GetCurrentSideboardDeck().DataModel.Premium;
    List<CollectibleCard> list = new List<CollectibleCard>(maxCardsPerPage);
    if (num == 1)
    {
        GAME_TAG tagToUse = GAME_TAG.ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE;
        foreach (CardDbfRecord cardDbfRecord in GameDbf.Card.GetRecords((CardDbfRecord record) => GameUtils.GetCardTagValue(record.ID, tagToUse) == 1, -1))
        {
            EntityDef refEntityDef = DefLoader.Get().GetEntityDef(cardDbfRecord.NoteMiniGuid).Clone();
            list.Add(new CollectibleCard(cardDbfRecord, refEntityDef, premium));
        }
        list.Sort(CollectionPageManager.OrderedZilliaxModulesSort);
    }
```

Zilliax 模块选择页面的组装。**关键用法**：只用 functional module tag（3377）来过滤 dbf 卡牌记录（`cardTagValue == 1`），然后按排序规则展示。这说明 functional 模块是模块页面的主查询维度——cosmetic 模块不在此路径中查询。写入方未在客户端代码中（`GetCardTagValue` 是从 dbf/CARD_TAG 读取的静态值）。

### GAME_TAG.cs — 枚举定义（行：2125）

```csharp
ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE,
```

（紧随 ZILLIAX_CUSTOMIZABLE_COSMETICMODULE = 3376，隐式赋值为 3377。）

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZILLIAX_CUSTOMIZABLE_COSMETICMODULE | 3376 | 配对 tag——外观模块。大量代码将两者并列检查（OR 条件）。GAME_TAG.cs 行 2123 |
| ZILLIAX_CUSTOMIZABLE_SAVED_VERSION | 3477 | 在 `IsZilliaxCard()` 中并列检查；`BuildSavedZilliaxVersions()` 中设为 1。GAME_TAG.cs 行 2131 |
| ZILLIAX_CUSTOMIZABLE_LINKED_COSMETICMOUDLE | 3450 | `BuildSavedZilliaxVersions()` 中随模块 tag 一起清零。GAME_TAG.cs 行 2127 |
| ZILLIAX_CUSTOMIZABLE_LINKED_FUNCTIONALMOUDLE | 3470 | `BuildSavedZilliaxVersions()` 中随模块 tag 一起清零。GAME_TAG.cs 行 2129 |
| MODULAR_ENTITY_PART_1 | 471 | 已保存版本中第一个功能模块的 dbf ID。GAME_TAG.cs 行 611 |
| MODULAR_ENTITY_PART_2 | 472 | 已保存版本中第二个功能模块的 dbf ID。GAME_TAG.cs 行 613 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非 Zilliax 功能模块 |
| 1 | 是 Zilliax 功能模块（Functional Module） |

### dbf 记录

8 张卡牌在 CARD_TAG 中配置此 tag，值均为 1。卡牌 ID: 104944-104951。均为 Zilliax 功能模块选项。
