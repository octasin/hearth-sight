# SIDEBOARD_TYPE (3427)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag, HasTag], 4 files, 4 call sites
> `_query_dbf_tag.py` -> 2 records (CARD_TAG.json) | `_query_card_tag.py` -> 2 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记一张卡牌的备牌栏（Sideboard）类型。炉石中有多种备牌系统：ETC 乐队（Elite Tauren Champion，玩家选择额外卡牌加入套牌）和 Zilliax Deluxe 3000（自定义模块系统）。此 tag 的值区分这两种备牌类型。

值是 `TAG_SIDEBOARD_TYPE` 枚举（0=NONE, 1=ETC, 2=ZILLIAX——后两个从代码行为推断）：

| 值 | 类型 | 行为 |
|----|------|------|
| 1 | ETC | `CollectionDeckTray` 中创建 ETC sideboard tray；`SideboardDeck` 通用路径 |
| 2 | ZILLIAX | `SideboardManager` 中创建 `ZilliaxSideboardDeck`（特殊子类）；`DeckRule_PlayerOwnsEachCopy` 中对 Zilliax 模块豁免所有权检查 |

客户端消费在四个点：

1. **`CollectionDeckTray`**（行 354）：读取 SIDEBOARD_TYPE，如果是 ETC（==1），创建 ETC 侧栏托盘
2. **`DeckRule_PlayerOwnsEachCopy`**（行 44）：检查 SIDEBOARD_TYPE != 2（即非 Zilliax），用于决定是否需要验证玩家拥有每张卡牌——Zilliax 模块豁免所有权检查
3. **`SideboardDeck`**（行 81）：构造函数中读取 SIDEBOARD_TYPE 设置自身类型，用于后续按钮标签等 UI 区分
4. **`SideboardManager`**（行 73）：创建 sideboard deck 时检查 SIDEBOARD_TYPE == 2 以区分 Zilliax 和普通 sideboard

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——2 张卡牌带有此 tag：1 张值为 1（ETC 类型），1 张值为 2（ZILLIAX 类型）。这是主卡牌（OwnerCard）的配置——备牌栏的拥有者携带此 tag，子卡牌（sideboard card）不携带。

### 生命周期

卡牌在 dbf 中静态配置。客户端在构筑套牌时读取（创建 sideboard deck 实例、验证套牌规则时）。

## 代码引用

### CollectionDeckTray.cs — 侧栏类型判断（行：354-364）

```csharp
TAG_SIDEBOARD_TYPE tag = entityDef.GetTag<TAG_SIDEBOARD_TYPE>(GAME_TAG.SIDEBOARD_TYPE);
if (tag == TAG_SIDEBOARD_TYPE.ETC)
{
    if (!this.m_ETCsideboardTray)
    {
        return;
    }
    this.m_currentSideboardTray = this.m_ETCsideboardTray;
    SideboardDeck sideboardDeck = editedDeck.SetEditedSideboard(entityDef.GetCardId(), deckTile.GetPremium());
    sideboardDeck.DataModel.HighlightEditButton = false;
    this.m_ETCsideboardTray.Show(sideboardDeck);
```

读取 SIDEBOARD_TYPE 并判断是否为 ETC 类型。如果是 ETC，使用专门的 `m_ETCsideboardTray` 显示备牌编辑界面。

### DeckRule_PlayerOwnsEachCopy.cs — 所有权验证豁免（行：42-45）

```csharp
private bool IsCardOwnershipRequired(EntityDef entityDef)
{
    return entityDef != null && entityDef.GetTag(GAME_TAG.SIDEBOARD_TYPE) != 2 && !entityDef.HasTag(GAME_TAG.IS_FABLED_BUNDLE_CARD);
}
```

"每位玩家拥有每张复制"的套牌规则验证。SIDEBOARD_TYPE == 2（Zilliax）的卡牌豁免所有权检查——Zilliax 模块不需要玩家实际拥有即可在构筑中使用（推测模块是解锁制而非拥有制）。

### SideboardDeck.cs — 构造函数初始化（行：73-92）

```csharp
int maxCards = 0;
int minCards = 0;
EntityDef entityDef = DefLoader.Get().GetEntityDef(this.OwnerCardDbId, true);
if (entityDef != null)
{
    maxCards = entityDef.GetTag(GAME_TAG.MAX_SIDEBOARD_CARDS);
    minCards = entityDef.GetTag(GAME_TAG.MIN_SIDEBOARD_CARDS);
}
this.SideboardType = entityDef.GetTag<TAG_SIDEBOARD_TYPE>(GAME_TAG.SIDEBOARD_TYPE);
this.DataModel = new DeckSideboardDataModel
{
    OwnerCardId = ownerCardId,
    MaxCards = maxCards,
    MinCards = minCards,
    Premium = premium,
    ButtonLabelText = SideboardDeck.GetSideboardButtonLabelForSideboardType(this.SideboardType)
};
```

SideboardDeck 基类构造函数。读取 SIDEBOARD_TYPE 存入 `this.SideboardType`，后续用于确定按钮标签文本等 UI 元素。MAX_SIDEBOARD_CARDS 和 MIN_SIDEBOARD_CARDS 也与备牌栏配置相关。

### SideboardManager.cs — 创建 sideboard deck（行：65-81）

```csharp
EntityDef entityDef = DefLoader.Get().GetEntityDef(ownerCardId);
if (entityDef != null && !entityDef.HasSideboard)
{
    return null;
}
SideboardDeck sideboardDeck = this.GetSideboard(ownerCardId);
if (sideboardDeck == null)
{
    if (GameUtils.GetCardTagValue(ownerCardId, GAME_TAG.SIDEBOARD_TYPE) == 2)
    {
        sideboardDeck = new ZilliaxSideboardDeck(ownerCardId, premium, this.MainDeck);
    }
    else
    {
        sideboardDeck = new SideboardDeck(ownerCardId, premium, this.MainDeck);
    }
    this.m_sideboards.Add(ownerCardId, sideboardDeck);
```

创建 sideboard deck 实例的工厂逻辑。SIDEBOARD_TYPE == 2 → 创建 `ZilliaxSideboardDeck`（特殊子类）；否则创建通用 `SideboardDeck`。这是区分 Zilliax 和 ETC 两种备牌系统的关键分支点。

### GAME_TAG.cs — 枚举定义（行：1679）

```csharp
SIDEBOARD_TYPE = 3427,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAX_SIDEBOARD_CARDS | 2931 | 同一构造函数中读取——备牌栏最大卡牌数。与 SIDEBOARD_TYPE 配合作出备牌栏容量决策 |
| MIN_SIDEBOARD_CARDS | 3459 | 同一构造函数中读取——备牌栏最小卡牌数 |
| IS_FABLED_BUNDLE_CARD | 4445 | `IsCardOwnershipRequired` 中并列检查——同属所有权验证豁免条件 |
| ZILLIAX_CUSTOMIZABLE_COSMETICMODULE | 3376 | Zilliax 系统的外观模块 tag。SIDEBOARD_TYPE=2 的卡牌使用 ZilliaxSideboardDeck，其内部依赖此 tag |
| ZILLIAX_CUSTOMIZABLE_FUNCTIONALMODULE | 3377 | Zilliax 系统的功能模块 tag |

## 值语义

**类型**：枚举（TAG_SIDEBOARD_TYPE）

| 值 | 含义 |
|----|------|
| 0 | NONE——无备牌栏 |
| 1 | ETC——Elite Tauren Champion 类型备牌栏 |
| 2 | ZILLIAX——Zilliax 自定义模块类型备牌栏 |

### dbf 记录

2 张卡牌在 CARD_TAG 中配置此 tag：1 张值为 1（ETC），1 张值为 2（Zilliax）。这两张卡牌是备牌系统的"拥有者"卡牌（OwnerCard），子卡牌不携带此 tag。
