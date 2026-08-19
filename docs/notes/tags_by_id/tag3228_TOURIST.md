# TOURIST (3228)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 7 files, 17 call sites
> `_query_dbf_tag.py` → 13 records (CARD_TAG.json) | `_query_card_tag.py` → 13 cards
> 🔵 客户端可验证

## 机制

此 tag 标记炉石的"游客"（Tourist）关键字卡牌。Tourist 是 Perils in Paradise 扩展引入的关键字——一张带有 Tourist 关键字的传说卡牌可以让你在构筑套牌时包含来自特定其他职业的卡牌。

tag 有两个属性：
- **存在性**（HasTag）：标记该卡牌是否为 Tourist 卡牌。
- **数值**（GetTag）：存储该 Tourist 卡牌允许包含的**目标职业**（TAG_CLASS 枚举值）。例如 tag 值为 4 = Paladin，则该 Tourist 卡牌允许包含 Paladin 职业的卡牌。

客户端消费分布在四个子系统：

1. **套牌构筑规则**（`DeckRule_TouristLimit`）：限制每个套牌最多 N 个 Tourist 卡牌。
2. **收藏管理 UI**（`CollectionDeck`、`CollectiblePageDisplay`、`CollectionDeckTray`、`DeckTrayCardListContent`）：根据 Tourist tag 值动态扩展套牌的可用职业列表，让玩家在构筑时浏览目标职业的卡牌。
3. **Tourist 事件处理**（`TouristCollectionCardEventHandler`）：管理 Tourist 卡牌在收藏界面的交互——选择 Tourist 卡牌时，自动跳转到目标职业的卡牌页面。
4. **Tooltip 显示**（`TooltipPanelManager`）：为 Tourist 卡牌生成关键词提示面板。

13 张卡牌在 CARD_TAG 中配置了此 tag，值分布在 1-14 之间（对应不同职业）。还有 11 个职业特定的 Tourist tag（如 `MAGE_TOURIST = 3606`、`PALADIN_TOURIST = 3607`），用于标识该卡牌的来源职业。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——13 张卡牌，每张的值指向目标职业的 TAG_CLASS。客户端通过 `GetTag(GAME_TAG.TOURIST)` 读取。

### 生命周期

卡牌在 dbf 中静态配置此 tag，对局中不会变化。客户端套牌构筑全程读取（构筑规则检查、职业列表计算、Tooltip 渲染）。

## 代码引用

### 套牌构筑规则

#### DeckRule_TouristLimit.cs — `CanAddToDeck()`（行：13-35）

```csharp
public override bool CanAddToDeck(EntityDef def, TAG_PREMIUM premium, CollectionDeck deck, out RuleInvalidReason reason)
{
    if (!def.HasTag(GAME_TAG.TOURIST))
    {
        reason = null;
        return true;
    }
    int num = 1;
    foreach (string cardId in deck.GetCardsWithCardID())
    {
        if (DefLoader.Get().GetEntityDef(cardId).HasTag(GAME_TAG.TOURIST))
        {
            num++;
        }
    }
    if (num > this.MaxTourists)
    {
        reason = new RuleInvalidReason(GameStrings.Get("GLUE_COLLECTION_DECK_RULE_TOO_MANY_TOURIST"), 0, false);
        return false;
    }
    reason = null;
    return true;
}
```

#### DeckRule_TouristLimit.cs — `IsDeckValid()`（行：38-50）

```csharp
public override bool IsDeckValid(CollectionDeck deck, out RuleInvalidReason reason)
{
    int num = 0;
    foreach (string cardId in deck.GetCardsWithCardID())
    {
        if (DefLoader.Get().GetEntityDef(cardId).HasTag(GAME_TAG.TOURIST))
        {
            num++;
        }
    }
    if (num > this.MaxTourists)
    {
        reason = new RuleInvalidReason(GameStrings.Get("GLUE_COLLECTION_DECK_RULE_TOO_MANY_TOURIST"), 0, false);
```

限制每个套牌的 Tourist 卡牌数量。两个方法（添加检查和有效性验证）使用相同的 HasTag 判断逻辑。

### 收藏管理 — 职业扩展

#### CollectionDeck.cs — `GetClasses()` 部分（行：2720-2735）

```csharp
List<TAG_CLASS> list = new List<TAG_CLASS>();
List<TAG_CLASS> heroClasses = this.GetHeroClasses();
list.AddRange(heroClasses);
foreach (CollectionDeckSlot collectionDeckSlot in this.m_slots)
{
    EntityDef entityDef = collectionDeckSlot.GetEntityDef();
    if (entityDef != null && entityDef.HasTag(GAME_TAG.TOURIST))
    {
        TAG_CLASS @class = entityDef.GetClass();
        if (heroClasses.Contains(@class))
        {
            TAG_CLASS tag = (TAG_CLASS)entityDef.GetTag(GAME_TAG.TOURIST);
            list.Add(tag);
        }
    }
}
```

遍历套牌中所有槽位，检测 Tourist 卡牌。如果 Tourist 的所属职业在英雄职业列表中，则将其 TOURIST tag 值（目标职业）加入套牌的可用职业列表。这允许玩家浏览目标职业的卡牌。

### Tourist 事件处理

#### TouristCollectionCardEventHandler.cs — 收藏页跳转（行：22-23）

```csharp
TAG_CLASS tag = (TAG_CLASS)entityDef.GetTag(GAME_TAG.TOURIST);
this.m_touristClass = tag;
```

读取 Tourist tag 值获取目标职业，用于自动跳转到该职业的卡牌页面和页签管理。

### Tooltip 渲染

#### TooltipPanelManager.cs（行：1201、1219）

通过 `HasTag(GAME_TAG.TOURIST)` 检测卡牌是否为 Tourist，为 Tourist 卡牌生成包含目标职业信息的关键词提示面板。

### GAME_TAG.cs — 枚举定义（行：1305）

```csharp
TOURIST = 3228,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAGE_TOURIST | 3606 | 职业特定 Tourist 标记——标识该卡牌的来源职业为 Mage |
| DRUID_TOURIST | 3605 | 职业特定 Tourist 标记（Druid） |
| WARRIOR_TOURIST | 3604 | 职业特定 Tourist 标记（Warrior） |
| HUNTER_TOURIST | 3603 | 职业特定 Tourist 标记（Hunter） |
| PALADIN_TOURIST | 3607 | 职业特定 Tourist 标记（Paladin） |
| PRIEST_TOURIST | 3602 | 职业特定 Tourist 标记（Priest） |
| WARLOCK_TOURIST | 3598 | 职业特定 Tourist 标记（Warlock） |
| ROGUE_TOURIST | 3597 | 职业特定 Tourist 标记（Rogue） |
| SHAMAN_TOURIST | 3600 | 职业特定 Tourist 标记（Shaman） |
| DEMON_HUNTER_TOURIST | 3601 | 职业特定 Tourist 标记（Demon Hunter） |
| DEATH_KNIGHT_TOURIST | 3599 | 职业特定 Tourist 标记（Death Knight） |

各职业 Tourist tag 的 ID 与 TOURIST (3228) 不同——3228 是通用的 Tourist 关键字 tag，存储目标职业；职业特定 tag 标记卡牌属于哪个职业的 Tourist。

## 值语义

**类型**：枚举（TAG_CLASS 职业值）

| 值 | 含义（目标职业） |
|----|---------|
| 1 | Death Knight |
| 2 | Druid |
| 3 | Hunter |
| 4 | Mage |
| 5 | Paladin |
| 6 | Priest |
| 7 | Rogue |
| 8 | Shaman |
| 9 | Warlock |
| 10 | Demon Hunter |
| 14 | Warrior |

### CARD_TAG 记录

13 张卡牌带有此 tag，值分布在 1-14 之间。值不连续（无 11/12/13），对应 TAG_CLASS 的实际枚举值。
