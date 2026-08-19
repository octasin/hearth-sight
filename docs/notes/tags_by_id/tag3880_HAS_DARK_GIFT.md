# HAS_DARK_GIFT (3880)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 1 records (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards
> `_classify.py` → depth: standard, dbf_richness: normal
> 🔵 客户端可验证

## 机制

HAS_DARK_GIFT 是一个引用型 tag——其值指向另一个实体的 entity ID。当实体值非零时，表示该实体持有一个"暗影赠礼"（Dark Gift）效果，赠礼来源实体可通过此 tag 的值查找到。

在客户端代码中，此 tag 仅以 GetTag 方式读取（无 HasTag/SetTag 引用），用于三个场景：

- **发现选择横幅**：在 `UpdateArtificialEnchantmentBannerAction.OnEnter()` 中，读取 HAS_DARK_GIFT 的值作为 entity ID，查找赠礼来源实体，将其名称和卡牌文本渲染到选择卡牌的横幅上。
- **发现关键词帮助**：在 `TooltipPanelManager.UpdateKeywordHelpForDiscover()` 中，如果实体 HAS_DARK_GIFT 非零且对应来源实体为法术牌（SPELL），则将该法术的关键词面板追加到当前实体的发现帮助面板中。
- **手牌悬停提示**：在 `TooltipPanelManager.SetupKeywordPanelIfNecessary()` 中，当悬停关键词为 HAS_DARK_GIFT 且对局模式为 GAMEPLAY 时，遍历实体的附魔（enchantments），筛选出 `IS_NIGHTMARE_BONUS == 1` 的附魔实体，将其名称和卡牌文本作为暗影赠礼关键词提示显示。若赠礼数量超过 2 个，则显示合并提示（`GLOBAL_KEYWORD_DARKGIFT_BONUS_MULTI`）。

### 值的来源

写入方未在客户端代码中——Assembly-CSharp 中无 SetTag 调用，推测值由服务端或 Power 运行时设置。dbf 中 CARD_TAG 无记录，1 条 KEYWORD_TEXT 记录仅用于工具提示排序（`m_tooltipInitOrder: 9750`），不影响 tag 值。

### 生命周期

推测值在对局中不变——赠礼来源在实体获得效果时确定，后续仅被读取用于 UI 渲染。客户端无修改此 tag 的代码路径。

## 代码引用

### UpdateArtificialEnchantmentBannerAction.cs — `OnEnter()`（行 85–113）

```csharp
int tag = actor.GetEntity().GetTag(GAME_TAG.HAS_DARK_GIFT);
Entity entity = GameState.Get().GetEntity(tag);
if (entity == null)
{
    global::Log.Spells.PrintError("{0}.OnEnter(): Choice card {1} doesn't have valid linked gift!", new object[]
    {
        this,
        cards[i]
    });
    base.Finish();
    return;
}
GameObject gameObject = (GameObject)values[i];
if (gameObject == null)
{
    global::Log.Spells.PrintError("{0}.OnEnter(): Banner is null!", new object[]
    {
        this
    });
    base.Finish();
    return;
}
UberText component = gameObject.transform.Find("HeaderName").GetComponent<UberText>();
UberText component2 = gameObject.transform.Find("BodyText").GetComponent<UberText>();
string name = entity.GetName();
string cardTextInHand = entity.GetCardTextInHand();
component.Text = name;
component2.Text = cardTextInHand;
```

在发现选择界面中，遍历选择卡牌，每张卡牌通过 HAS_DARK_GIFT 的值查找到关联的赠礼实体，将该实体的名称和卡牌文本填充到对应选择卡牌的横幅（HeaderName / BodyText）上。

### TooltipPanelManager.cs — `UpdateKeywordHelpForDiscover()`（行 900–914）

```csharp
if (entity.GetTag(GAME_TAG.HAS_DARK_GIFT) != 0)
{
    Entity entity2 = GameState.Get().GetEntity(entity.GetTag(GAME_TAG.HAS_DARK_GIFT));
    if (entity2 != null && entity2.GetCardType() == TAG_CARDTYPE.SPELL)
    {
        EntityBase mainEntityBaseForKeyword;
        List<EntityBase> list;
        this.GetDesiredEntityBaseForEntity(entity, false, out mainEntityBaseForKeyword, out list);
        EntityBase item;
        this.GetDesiredEntityBaseForEntity(entity2, false, out item, out list);
        this.SetUpPanels(mainEntityBaseForKeyword, new List<EntityBase>
        {
            item
        });
    }
```

在发现阶段的关键词帮助更新中，检查当前实体是否持有暗影赠礼。若 HAS_DARK_GIFT 值非零且对应来源实体为法术牌，则将来源法术添加到关键词面板渲染列表中——使得发现界面的提示同时展示卡牌本体及其暗影赠礼法术的关键词信息。

### TooltipPanelManager.cs — `SetupKeywordPanelIfNecessary()`（行 1724–1774）

```csharp
else if (num != 0 && tag == GAME_TAG.HAS_DARK_GIFT && mode == SceneMgr.Mode.GAMEPLAY)
{
    if (entityBase.GetTag<TAG_ZONE>(GAME_TAG.ZONE) != TAG_ZONE.HAND)
    {
        return false;
    }
    int entityId3 = entityBase.GetEntityId();
    Entity entity5 = GameState.Get().GetEntity(entityId3);
    if (entity5 == null)
    {
        Log.Gameplay.PrintWarning("Unable to locate the parent entity for entityId {0}", new object[]
        {
            entityId3
        });
        return false;
    }
    List<Entity> displayedEnchantments = entity5.GetDisplayedEnchantments(false);
    List<Entity> list = new List<Entity>();
    foreach (Entity entity6 in displayedEnchantments)
    {
        if (entity6.GetTag(GAME_TAG.IS_NIGHTMARE_BONUS) == 1)
        {
            list.Add(entity6);
        }
    }
    if (list.Count == 0)
    {
        Log.Gameplay.PrintWarning("{0} claims to have dark gifts but doesn't have any dark gift enchantments attatched", new object[]
        {
            entityBase
        });
        return false;
    }
    if (list.Count > 2)
    {
        string headline = GameStrings.Format("GLOBAL_KEYWORD_DARKGIFT_BONUS_MULTI", Array.Empty<object>());
        string description3 = GameStrings.Format("GLOBAL_KEYWORD_DARKGIFT_BONUS_MULTI_TEXT", new object[]
        {
            list.Count
        });
        this.SetupTooltipPanel(headline, description3);
    }
    else
    {
        foreach (Entity entity7 in list)
        {
            string headline2 = GameStrings.Get("GLOBAL_KEYWORD_DARKGIFT_BONUS");
            this.SetupTooltipPanel(headline2, entity7.GetCardTextInHand());
        }
    }
    return true;
}
```

在关键词提示面板渲染中处理 HAS_DARK_GIFT 关键词。仅在 GAMEPLAY 模式下且实体位于手牌时生效。通过 `GetDisplayedEnchantments()` 获取实体的附魔列表，筛选 `IS_NIGHTMARE_BONUS == 1` 的附魔实体作为暗影赠礼。根据赠礼数量走不同渲染路径：2 个及以下逐个展示各赠礼的卡牌文本；超过 2 个时合并显示数量统计提示（`GLOBAL_KEYWORD_DARKGIFT_BONUS_MULTI`）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IS_NIGHTMARE_BONUS | 3567 | 用于识别附魔实体是否为暗影赠礼——在 HAS_DARK_GIFT 的提示面板渲染中作为附魔筛选条件（`GetTag(GAME_TAG.IS_NIGHTMARE_BONUS) == 1`） |

## 值语义

**类型**：引用（entity ID）

| 值 | 含义 |
|----|------|
| 0 | 无暗影赠礼 |
| >0 | 赠礼来源实体的 entity ID——客户端通过 `GameState.Get().GetEntity(value)` 查找对应实体，获取其名称、卡牌文本和关键词信息 |

## dbf

CARD_TAG 无记录——此 tag 的值由服务端在运行时写入，非 dbf 静态配置。

1 条 KEYWORD_TEXT 记录（`m_ID: 352`），`m_noteDesc` 注明 "This tooltip is generated in code, the entry here exists to set sort order and link to the correct tag"，`m_tooltipInitOrder: 9750`。该记录仅用于关键词提示系统的排序和 tag 关联，不影响 tag 值的读写。
