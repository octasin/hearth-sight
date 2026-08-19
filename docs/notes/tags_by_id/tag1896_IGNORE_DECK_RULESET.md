# IGNORE_DECK_RULESET (1896)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

标记一张卡牌应被所有卡组构建规则忽略。当实体拥有此 tag 时，客户端的卡组验证逻辑将其排除在规则检查之外——不参加卡组大小限制、不触发职业限制等规则校验。

客户端有两处消费，均在卡组构建验证流程中：

1. **通用规则豁免**：`DeckRuleset.EntityIgnoresRuleset()` 提供便捷查询，被其他规则检查逻辑调用以判断某卡牌是否应跳过验证。
2. **卡组大小规则豁免**：`DeckRule_DeckSize` 在计算卡组有效大小时，若卡牌有此 tag，直接返回 `int.MaxValue` 作为修正后卡组大小——实际效果是此卡牌不占卡组槽位。

### 值的来源

dbf 无记录——推测通过卡牌配置设置。写入方未在客户端代码中。

### 生命周期

卡组编辑和验证时由客户端读取。对局中不使用——此 tag 仅用于卡组构建阶段的规则校验。

## 代码引用

### DeckRuleset.cs — `EntityIgnoresRuleset()`（行：521-524）

```csharp
public bool EntityIgnoresRuleset(EntityDef def)
{
    return def.HasTag(GAME_TAG.IGNORE_DECK_RULESET);
}
```

通用便捷查询方法，封装 HasTag 检查。其他规则验证逻辑通过此方法判断某卡牌是否应被跳过。

### DeckRule_DeckSize.cs — 卡组大小规则（行：128-141）

```csharp
foreach (CollectionDeckSlot collectionDeckSlot in deck.GetSlots())
{
    EntityDef entityDef = DefLoader.Get().GetEntityDef(collectionDeckSlot.CardID);
    if (entityDef.HasTag(GAME_TAG.DECK_RULE_MOD_DECK_SIZE))
    {
        modifiedDeckSize = entityDef.GetTag(GAME_TAG.DECK_RULE_MOD_DECK_SIZE);
        return true;
    }
    if (entityDef.HasTag(GAME_TAG.IGNORE_DECK_RULESET))
    {
        modifiedDeckSize = int.MaxValue;
        return true;
    }
}
```

卡组大小规则校验遍历所有卡牌槽位时，若发现某卡牌有此 tag，将修正后卡组大小设为 `int.MaxValue`。这使任何卡组大小上限检查都失效——携带此 tag 的卡牌被视作无限大（实际不占用槽位）。

### GAME_TAG.cs — 枚举定义（行：1537）

```csharp
IGNORE_DECK_RULESET = 1896,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DECK_RULE_MOD_DECK_SIZE | — | 同代码块（DeckRule_DeckSize.cs）：两个 tag 都被检查以修改卡组有效大小——DECK_RULE_MOD_DECK_SIZE 设置精确值，IGNORE_DECK_RULESET 设为无限大 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常卡牌——受所有卡组构建规则约束 |
| 1 | 忽略卡组规则——被所有规则校验跳过，不占卡组槽位 |
