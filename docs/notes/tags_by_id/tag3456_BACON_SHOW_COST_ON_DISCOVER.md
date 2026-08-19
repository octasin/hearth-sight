# BACON_SHOW_COST_ON_DISCOVER (3456)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` -> 2 records (CARD_TAG.json) | `_query_card_tag.py` -> 2 cards
> Blue circle 客户端可验证

## 机制

此 tag 用于酒馆战棋（Battlegrounds）中控制 Discover 卡牌的费用显示。在酒馆战棋中，某些 Discover 产生的卡牌需要显示其费用（铸币消耗），而非常规的无费用显示。

客户端消费在两个位置：

1. **`ChoiceCardMgr.ActivateChoiceCardStateSpells()`**（行 1456）：在激活选择卡牌（Discover 选项）的状态 spell 时，如果实体有此 tag，调用 `actor.SetShowCostOverride(1)` 强制显示卡牌费用，然后更新文本组件。行 1462 中再次检查此 tag 用于 `flag2` 判断——影响科技等级法力水晶的显示逻辑。

2. **`Actor.UseCoinManaGemForChoiceCard()`**（行 6651）：在判断是否对选择卡牌使用硬币法力水晶时，Battlegrounds 模式下非任务实体如果有此 tag，则绕过常规限制使用硬币法力水晶。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——2 张卡牌带有此 tag。写入方推测在 dbf 中静态配置，客户端仅读取。

### 生命周期

卡牌在 dbf 中静态配置。客户端在 Discover 界面展示选择卡牌时读取。

## 代码引用

### ChoiceCardMgr.cs — `ActivateChoiceCardStateSpells()`（行：1450-1462）

```csharp
private void ActivateChoiceCardStateSpells(Card card)
{
    Actor actor = card.GetActor();
    if (actor != null)
    {
        Entity entity = card.GetEntity();
        if (entity.HasTag(GAME_TAG.BACON_SHOW_COST_ON_DISCOVER))
        {
            actor.SetShowCostOverride(1);
            actor.UpdateTextComponents(entity);
        }
        bool flag = actor.UseTechLevelManaGem(false);
        bool flag2 = entity.HasTag(GAME_TAG.BACON_SHOW_COST_ON_DISCOVER) || !flag;
```

在 Discover 卡牌展示时，检查此 tag 后强制显示费用（`SetShowCostOverride(1)`）并更新文本。flag2 也使用此 tag 控制科技等级宝石的显示。

### Actor.cs — `UseCoinManaGemForChoiceCard()`（行：6648-6652）

```csharp
public bool UseCoinManaGemForChoiceCard()
{
    GameEntity gameEntityIfAllowed = this.GetGameEntityIfAllowed();
    return gameEntityIfAllowed != null && gameEntityIfAllowed.HasTag(GAME_TAG.COIN_MANA_GEM_FOR_CHOICE_CARDS) && (!GameMgr.Get().IsBattlegrounds() || this.m_entity == null || !this.m_entity.IsQuest() || this.m_entity.HasTag(GAME_TAG.BACON_SHOW_COST_ON_DISCOVER));
}
```

判断是否对选择卡牌使用硬币法力水晶宝石。在 Battlegrounds 模式下，如果实体是 quest 但没有此 tag，则禁用硬币宝石（最后一个条件需要此 tag 为 true 才能通过）。这意味着 Discover 中需要显示费用的卡牌必须携带此 tag 才能显示硬币法力水晶样式。

### GAME_TAG.cs — 枚举定义（行：1839）

```csharp
BACON_SHOW_COST_ON_DISCOVER = 3456,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COIN_MANA_GEM_FOR_CHOICE_CARDS | 1643 | `UseCoinManaGemForChoiceCard()` 中的前置条件——启用选择卡牌的硬币法力水晶样式 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 不强制显示费用——Discover 卡牌无费用展示 |
| 1 | 强制显示费用——Discover 卡牌显示铸币消耗 |

### dbf 记录

2 张卡牌在 CARD_TAG 中配置此 tag。
