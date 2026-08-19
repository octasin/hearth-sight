# UI_BUFF_HEALTH_UP (1294)

## 机制

标记一个附魔（enchantment）在应用于地下城冒险（Dungeon Crawl）卡组中的卡牌时，应增加该卡牌的生命值（Health）。这是一个纯 UI/presentation 层面的 tag —— 它只影响卡组编辑器中卡牌属性的显示，不影响实际对局中的数值。

在 `CollectionDeck.AddCard_DungeonCrawlBuff()` 中，当地下城冒险 buff 以附魔形式添加到卡组卡牌时，方法遍历附魔列表，读取每个附魔 EntityDef 的 `UI_BUFF_HEALTH_UP` tag 值。若非零，则将该值累加到卡牌 entity override 的 `HEALTH` tag 上。类似地还有 `UI_BUFF_ATK_UP`（攻击力）、`UI_BUFF_COST_UP`（费用增加）、`UI_BUFF_COST_DOWN`（费用减少）、`UI_BUFF_SET_COST_ZERO`（费用置零）、`UI_BUFF_DURABILITY_UP`（耐久度）。

**值的来源**：CARD_TAG.json 中有 4 条记录，值域 {1, 2, 4}。tag 出现在附魔实体的静态数据中（dbf），不在卡牌本体上。

**类型**：数值

**生命周期**：附魔 EntityDef 中的静态值，创建时确定，对局中不变。仅在 `AddCard_DungeonCrawlBuff()` 中读取一次以计算 entity override 显示值。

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

此方法是六个 UI_BUFF tag 的唯一客户端消费端。对于 `UI_BUFF_HEALTH_UP`：从附魔 EntityDef 读取值，累加到卡牌的 `HEALTH` entity override 上，使卡组编辑器显示增加后的生命值。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| UI_BUFF_ATK_UP | 1297 | 同一方法中处理，增加 ATK |
| UI_BUFF_COST_DOWN | 1296 | 同一方法中处理，减少 COST（不低于 0） |
| UI_BUFF_SET_COST_ZERO | 1295 | 同一方法中处理，将 COST 直接置零 |
| UI_BUFF_COST_UP | 1298 | 同一方法中处理，增加 COST |
| UI_BUFF_DURABILITY_UP | 1443 | 同一方法中处理，增加 HEALTH（从代码看耐久度也写入 HEALTH tag，推测武器系统复用 HEALTH 字段表示耐久度） |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 该附魔不提供生命值加成 |
| 1 | 生命值 +1 |
| 2 | 生命值 +2 |
| 4 | 生命值 +4 |

CARD_TAG.json 中共 4 条记录，值域 {1, 2, 4}。

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 这些附魔 entity 由谁生成、何时生成 | 客户端代码中未找到创建这些附魔 EntityDef 的逻辑 | 服务端/地下城系统逻辑 |
| 2 | UI_BUFF 是否在非地下城模式中使用 | 客户端仅在一处方法中读取（`AddCard_DungeonCrawlBuff`），但附魔 EntityDef 的 tag 来自 dbf 静态数据 | 可能仅在 Dungeon Crawl 中生效 |
