# HEROIC_HERO_POWER (1282)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` → 94 records (CARD_TAG.json) | `_query_card_tag.py` → 94 cards

## 机制

HEROIC_HERO_POWER 标记英雄在冒险模式英雄难度下的技能牌 ID。值为整数，存储的是一张技能卡牌的 dbf ID（cardDbId）。客户端代码中仅有一处引用：`AdventureDungeonCrawlDisplay` 在英雄模式下加载 Boss 技能面板时，通过 `GetCardTagValue` 读取此 tag 获取英雄难度的技能牌 ID，用于加载和显示。

若此 tag 值为 0（非英雄模式或无英雄技能），回退到默认技能查找逻辑 `GetHeroPowerCardIdFromHero()`。

## 代码引用

### AdventureDungeonCrawlDisplay.cs — Boss 技能加载（行：2161）

```csharp
string cardId2 = def.EntityDef.GetCardId();
if (GameUtils.IsModeHeroic(this.m_dungeonCrawlData.GetSelectedMode()))
{
    int cardTagValue = GameUtils.GetCardTagValue(cardId2, GAME_TAG.HEROIC_HERO_POWER);
    if (cardTagValue != 0)
    {
        text = GameUtils.TranslateDbIdToCardId(cardTagValue, false);
    }
}
if (string.IsNullOrEmpty(text))
{
    text = GameUtils.GetHeroPowerCardIdFromHero(cardId2);
}
```

在冒险地下城模式中，若为英雄难度，先尝试从 HEROIC_HERO_POWER tag 获取技能牌 dbf ID。若值为 0（未配置），回退到通过英雄 cardId 查找默认技能。读取到的技能卡 ID 用于加载技能卡牌的完整 Def 并渲染面板。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 94 | 94 张卡牌有 HEROIC_HERO_POWER 配置，每张值唯一（各有独立 cardDbId），isReferenceTag 全为 0 |

值分布为 94 个不同的 cardDbId（范围 ~55987 ~ 59398），每张卡牌对应一个英雄难度下的替代技能。这些值指向英雄技能卡牌的 dbf ID，通过 `TranslateDbIdToCardId` 转换后加载。

## 值语义

**类型**：整数引用（cardDbId）。非零值时指向一张技能卡牌的 dbf ID；值为 0 表示无英雄技能配置，回退到默认。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HERO_POWER | 24 | 同域——英雄技能本体 tag（推测）。HEROIC_HERO_POWER 是英雄难度下的技能替代 |
