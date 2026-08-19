# ALTERNATE_MOUSE_OVER_CARD (1132)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 89 records (CARD_TAG.json) | `_query_card_tag.py` → 89 cards

## 机制

ALTERNATE_MOUSE_OVER_CARD 指定一张卡牌的"替代悬停大图"。当玩家将鼠标悬停在一张卡牌上时，客户端通常显示该卡牌自身的大图（BigCard）。但如果卡牌拥有此 tag，客户端会加载 tag 值指定的另一张卡牌的 EntityDef 来渲染大图——即鼠标悬停看到的是另一张卡牌的视觉效果。

客户端中有两个消费场景：

1. **BigCard.cs**：大卡显示系统。读取此 tag 的值（一个 card DB ID），若不为 0，加载对应卡牌的 EntityDef 替代原始卡牌的定义用于渲染大图。特殊处理：酒馆战棋英雄伙伴（BATTLEGROUND_HERO_BUDDY）会覆盖此逻辑使用 buddy 专属卡图。
2. **TooltipPanelManager.cs**：关键词 tooltip。在查找关键词 tooltip 的实体时，若此 tag 非 0，以其值作为 EntityDef 用作 tooltip 的基础实体。

CARD_TAG 中有 89 条记录，每条记录的 tagValue 是替代卡牌的 card DB ID（如 67137、68034 等）。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 89 条记录，tagValue 为目标卡牌的数据库 ID。

### 生命周期

卡牌的静态属性——对局初始化时由服务端设置，对局中不变。

## 代码引用

### BigCard.cs — `SetupActor()` 大图替换（行：1944-1974）
```csharp
GhostCard.Type ghostType = (GhostCard.Type)entity.GetTag(GAME_TAG.MOUSE_OVER_CARD_APPEARANCE);
if (card.GetEntity().IsDormant())
{
    ghostType = GhostCard.Type.DORMANT;
}
actor.GhostCardEffect(ghostType, entity.GetPremiumType(), false);
EntityDef entityDef = entity.GetEntityDef();
DefLoader.DisposableCardDef disposableCardDef = card.ShareDisposableCardDef();
int num = entity.GetTag(GAME_TAG.ALTERNATE_MOUSE_OVER_CARD);
bool flag = entity.GetCardType() == TAG_CARDTYPE.BATTLEGROUND_HERO_BUDDY;
bool flag2 = entity.IsCoinBasedHeroBuddy();
if (flag)
{
    num = this.GetBuddyCardId(entity, card);
    actor.SetEntity(null);
}
EntityDef entityDef2 = null;
if (num != 0)
{
    entityDef2 = DefLoader.Get().GetEntityDef(num, true);
    if (entityDef2 == null)
    {
        Log.Gameplay.PrintError("BigCard.SetupActor(): Unable to load EntityDef for card ID {0}.", new object[] { num });
    }
    else
    {
        entityDef = entityDef2;
    }
    DefLoader.DisposableCardDef cardDef = DefLoader.Get().GetCardDef(num);
```
读取此 tag 的值后，若不为 0 且实体不是酒馆战棋英雄伙伴，通过 `DefLoader.Get().GetEntityDef(num)` 加载替代卡牌的 EntityDef 替换当前 entityDef。此替换会影响后续整个大图渲染流程。酒馆战棋英雄伙伴通过 `GetBuddyCardId()` 单独处理。

### TooltipPanelManager.cs — 关键词 tooltip 基础实体替换（行：117-124）
```csharp
int tag = entity.GetTag(GAME_TAG.ALTERNATE_MOUSE_OVER_CARD);
if (tag != 0)
{
    EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
    if (entityDef != null)
    {
        mainEntityBaseForKeyword = entityDef;
        return;
```
在构建关键词 tooltip 时，若实体拥有此 tag，使用 tag 值指向的 EntityDef 作为 tooltip 的基础实体而非原始实体。这意味着 tooltip 面板会显示替代卡牌的关键词信息。

### GAME_TAG.cs — 枚举定义
```csharp
ALTERNATE_MOUSE_OVER_CARD = 1132,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MOUSE_OVER_CARD_APPEARANCE | 1142 | 同上下文：BigCard.SetupActor 中相邻行读取——控制悬停时的 ghost card 视觉效果类型 |

## 值语义

**类型**：数值（card DB ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无替代——使用卡牌自身的大图 |
| >0 | 替代卡牌的 DB ID——鼠标悬停时显示此 ID 对应卡牌的大图和 tooltip |
