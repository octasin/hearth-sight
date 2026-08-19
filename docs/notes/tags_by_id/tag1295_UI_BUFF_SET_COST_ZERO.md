# UI_BUFF_SET_COST_ZERO (1295)

## 机制

标记一个附魔（enchantment）在应用于地下城冒险（Dungeon Crawl）卡组中的卡牌时，应将该卡牌的费用直接置零。这是一个纯 UI/presentation 层面的 tag —— 它只影响卡组编辑器中卡牌属性的显示，不影响实际对局中的数值。

在 `CollectionDeck.AddCard_DungeonCrawlBuff()` 中，当地下城冒险 buff 以附魔形式添加到卡组卡牌时，方法读取附魔 EntityDef 的 `UI_BUFF_SET_COST_ZERO` tag。若值非零，则直接将卡牌 entity override 的 `COST` tag 设为 0。与其他 UI_BUFF tag 不同，此 tag 是布尔型——有值即生效，不关心具体数值大小。

**值的来源**：CARD_TAG.json 中有 2 条记录，值均为 1。tag 出现在附魔实体的静态数据中（dbf），不在卡牌本体上。

**类型**：布尔（有值/无值）

**生命周期**：附魔 EntityDef 中的静态值，创建时确定，对局中不变。仅在 `AddCard_DungeonCrawlBuff()` 中读取一次以设置 entity override。

## 代码引用

### CollectionDeck.cs — `AddCard_DungeonCrawlBuff()`（行：1891-1938）

```csharp
public bool AddCard_DungeonCrawlBuff(string cardId, TAG_PREMIUM premium, List<int> enchantments)
{
    CollectionDeckSlot collectionDeckSlot = this.InsertSlotWithCard(cardId, premium, true, 1);
    if (collectionDeckSlot == null)
    {
        return false;
    }
    collectionDeckSlot.CreateEntityDefOverride();
    foreach (int dbId in enchantments)
    {
        EntityDef entityDef = DefLoader.Get().GetEntityDef(dbId, true);
        int tag = entityDef.GetTag(GAME_TAG.UI_BUFF_ATK_UP);
        if (tag != 0)
        {
            int tag2 = collectionDeckSlot.m_entityDefOverride.GetTag(GAME_TAG.ATK);
            collectionDeckSlot.m_entityDefOverride.SetTag(GAME_TAG.ATK, tag2 + tag);
        }
        int tag3 = entityDef.GetTag(GAME_TAG.UI_BUFF_HEALTH_UP);
        if (tag3 != 0)
        {
            int tag4 = collectionDeckSlot.m_entityDefOverride.GetTag(GAME_TAG.HEALTH);
            collectionDeckSlot.m_entityDefOverride.SetTag(GAME_TAG.HEALTH, tag4 + tag3);
        }
        int tag5 = entityDef.GetTag(GAME_TAG.UI_BUFF_DURABILITY_UP);
        if (tag5 != 0)
        {
            int tag6 = collectionDeckSlot.m_entityDefOverride.GetTag(GAME_TAG.HEALTH);
            collectionDeckSlot.m_entityDefOverride.SetTag(GAME_TAG.HEALTH, tag6 + tag5);
        }
        int tag7 = entityDef.GetTag(GAME_TAG.UI_BUFF_COST_UP);
        if (tag7 != 0)
        {
            int tag8 = collectionDeckSlot.m_entityDefOverride.GetTag(GAME_TAG.COST);
            collectionDeckSlot.m_entityDefOverride.SetTag(GAME_TAG.COST, tag8 + tag7);
        }
        int tag9 = entityDef.GetTag(GAME_TAG.UI_BUFF_COST_DOWN);
        if (tag9 != 0)
        {
            int tag10 = collectionDeckSlot.m_entityDefOverride.GetTag(GAME_TAG.COST);
            collectionDeckSlot.m_entityDefOverride.SetTag(GAME_TAG.COST, Math.Max(tag10 - tag9, 0));
        }
        if (entityDef.GetTag(GAME_TAG.UI_BUFF_SET_COST_ZERO) != 0)
        {
            collectionDeckSlot.m_entityDefOverride.SetTag(GAME_TAG.COST, 0);
        }
    }
    return true;
}
```

此方法是六个 UI_BUFF tag 的唯一客户端消费端。对于 `UI_BUFF_SET_COST_ZERO`：直接覆盖 COST 为 0，不同于 `UI_BUFF_COST_DOWN`（减少）和 `UI_BUFF_COST_UP`（增加）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| UI_BUFF_ATK_UP | 1297 | 同一方法中处理，增加 ATK |
| UI_BUFF_HEALTH_UP | 1294 | 同一方法中处理，增加 HEALTH |
| UI_BUFF_COST_DOWN | 1296 | 同一方法中处理，减少 COST（不低于 0） |
| UI_BUFF_COST_UP | 1298 | 同一方法中处理，增加 COST |
| UI_BUFF_DURABILITY_UP | 1443 | 同一方法中处理，增加 HEALTH（武器耐久度复用 HEALTH tag） |

## 值语义

**类型**：布尔（有值/无值）

| 值 | 含义 |
|----|------|
| 0 | 不生效，费用保持原值 |
| 非零（实际记录中均为 1） | 将该卡牌的费用置为 0 |

CARD_TAG.json 中共 2 条记录，值均为 1。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 这些附魔 entity 由谁生成、何时生成 | 客户端代码中未找到创建这些附魔 EntityDef 的逻辑 | 服务端/地下城系统逻辑 |
| 2 | UI_BUFF 是否在非地下城模式中使用 | 客户端仅在一处方法中读取（`AddCard_DungeonCrawlBuff`），但附魔 EntityDef 的 tag 来自 dbf 静态数据 | 可能仅在 Dungeon Crawl 中生效 |
