# IS_BACON_POOL_MINION (1456)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` → 423 records (CARD_TAG 393 + SUBSET_RULE 30) | `_query_card_tag.py` → 393 cards

## 机制

IS_BACON_POOL_MINION 标记一张卡牌是否属于酒馆战棋的随从池（Bacon = Battlegrounds 内部代号）。客户端代码中仅有一处引用：`GameUtils.IsCardInBattlegroundsPool()` 方法通过 `GetCardTagValue(cardId, IS_BACON_POOL_MINION) == 1` 判断卡牌是否在战棋卡池中。

判定逻辑为 OR：`IS_BACON_POOL_MINION == 1 || BACON_HERO_CAN_BE_DRAFTED == 1`——满足其一即视为在战棋池中。此方法的调用方决定哪些卡牌可以在战棋中出现。

这是一个静态 dbf 标记：值由 dbf CARD_TAG 配置，客户端仅读取，不写入。

## 代码引用

### GameUtils.cs — `IsCardInBattlegroundsPool()`（行：75-78）

```csharp
public static bool IsCardInBattlegroundsPool(string cardId)
{
    return GameUtils.GetCardTagValue(cardId, GAME_TAG.IS_BACON_POOL_MINION) == 1 
        || GameUtils.GetCardTagValue(cardId, GAME_TAG.BACON_HERO_CAN_BE_DRAFTED) == 1;
}
```

判断卡牌是否在战棋卡池中。两条件 OR：(1) IS_BACON_POOL_MINION==1——随从池随从；(2) BACON_HERO_CAN_BE_DRAFTED==1——可选的英雄。返回 true 表示该卡牌在战棋模式中可以被选中/出现。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 393 | 393 张卡牌配置了值为 1（布尔标记——在随从池中），占战棋全部可抽取随从 |
| SUBSET_RULE | 30 | 30 条子集规则引用此 tag 进行卡池过滤（如按随从类型、星级等筛选） |

dbf richness 为 rich（423 条总记录），反映此 tag 是战棋卡池系统的核心标记。

## 值语义

**类型**：布尔（0/1）。1 = 卡牌在酒馆战棋随从池中；0 = 不在。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_CAN_BE_DRAFTED | 不详 | 同 IsCardInBattlegroundsPool() 中的另一判定条件——标记可选英雄 |
| COLLECTIBLE | 255 | 同域——标准模式的收集标记，与 IS_BACON_POOL_MINION 类似但作用域不同（推测） |
