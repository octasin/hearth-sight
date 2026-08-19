# SHOW_DISCOVER_FROM_DECK (1816)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards

## 机制

控制 Discover（发现）选择界面是否显示卡牌来源为"从牌库发现"。当拥有此 tag 的实体触发 Discover 效果时，客户端在展示选择卡片时设置 `m_showFromDeck` 标志——从名称推断，这会让 UI 以视觉方式告知玩家这些选项来自牌库而非随机生成池。`m_showFromDeck` 的具体 UI 消费代码未在 index 中记录。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 1 条记录，值为 1。

### 生命周期

触发 Discover 效果时由客户端在 ChoiceCardMgr 中读取。对局中不变——由 dbf 静态配置。

## 代码引用

### ChoiceCardMgr.cs — Discover 选择状态初始化（行：705-728）

```csharp
state.m_hasBeenConcealed = false;
state.m_hasBeenRevealed = false;
state.m_choiceID = choices.ID;
state.m_hideChosen = choices.HideChosen;
state.m_sourceEntityId = choices.Source;
state.m_preTaskList = preChoiceTaskList;
state.m_xObjs = new Map<int, GameObject>();
Entity entity = GameState.Get().GetEntity(choices.Source);
if (entity != null)
{
    state.m_showFromDeck = entity.HasTag(GAME_TAG.SHOW_DISCOVER_FROM_DECK);
    state.m_isMagicItemDiscover = entity.HasTag(GAME_TAG.BACON_IS_MAGIC_ITEM_DISCOVER);
    state.m_isShopChoice = entity.HasTag(GAME_TAG.IS_SHOP_CHOICE);
}
if (state.m_isMagicItemDiscover)
{
    this.m_ChoiceData.m_CardHideTime = 0f;
    this.m_ChoiceData.m_CardShowTime = 0f;
}
else
{
    this.m_ChoiceData.m_CardHideTime = 0.2f;
    this.m_ChoiceData.m_CardShowTime = 0.2f;
}
```

在初始化 Discover 选择状态时，从触发源实体读取 `SHOW_DISCOVER_FROM_DECK` tag，决定是否将选择界面标记为"从牌库展示"模式。同一处还检查了另外两个相关的 Discover 展示选项：`BACON_IS_MAGIC_ITEM_DISCOVER`（酒馆魔法物品发现）和 `IS_SHOP_CHOICE`（商店选择）。

### GAME_TAG.cs — 枚举定义（行：717）

```csharp
SHOW_DISCOVER_FROM_DECK = 1816,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_IS_MAGIC_ITEM_DISCOVER | 3565 | 并列：同一代码块中检查，控制酒馆魔法物品发现的选择展示 |
| IS_SHOP_CHOICE | 4480 | 并列：同一代码块中检查，控制商店选择界面的展示 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 标准 Discover 展示——不显示"从牌库"来源标记 |
| 1 | 显示为"从牌库发现"——选择界面以牌库抽取方式展示选项卡片 |
