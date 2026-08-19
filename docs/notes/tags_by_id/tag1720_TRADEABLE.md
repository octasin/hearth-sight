# TRADEABLE (1720)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 76 records (CARD_TAG 69 + KEYWORD_TEXT 1 + SUBSET_RULE 6) | `_query_card_tag.py` → 69 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

TRADEABLE（"可交易"）是炉石的关键词能力。具有 TRADEABLE 的卡牌在玩家手牌中时，可以消耗 1 点法力值将其洗入牌库并抽一张新牌。这个"交易"动作通过手牌中的卡牌操作选项（Deck Action Option）触发。

### 值的来源

主要来自 dbf 静态配置（CARD_TAG 中 69 张卡牌，全部 value=1）。其中 64 条为 isPowerKeywordTag（卡牌自身关键词），13 条为 isReferenceTag（通过引用获得）。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_TRADE`。有 6 条 SUBSET_RULE 记录使用此 tag 按值为 0 的条件排除（筛选非 TRADEABLE 卡牌）。

### 生命周期

卡牌设计时在 CARD_TAG 中静态配置。对局中手牌中的可交易卡牌会在 UI 上显示"交易"操作选项。客户端在 Network.cs 的 `IsDeckActionOption()` 中判断操作选项是否为"交易"类型，以及在 EntityBase.cs 的 `IsTradeable()` 中提供便捷查询。交易本身（洗入牌库、抽牌）由服务端处理。

## 代码引用

### EntityBase.cs — `IsTradeable()`（行：1224）

```csharp
public bool IsTradeable()
{
    return this.HasTag(GAME_TAG.TRADEABLE);
}
```

实体属性便捷查询方法。用 HasTag 检查 TRADEABLE 是否为真。这是布尔关键词 tag 的标准查询模式。

### Network.cs — `IsDeckActionOption()`（行：12204）

```csharp
public bool IsDeckActionOption()
{
    GAME_TAG powerKeyword = this.PowerKeyword;
    return powerKeyword == GAME_TAG.TRADEABLE || powerKeyword == GAME_TAG.FORGE || powerKeyword == GAME_TAG.PREPARE || powerKeyword == GAME_TAG.BACON_DUO_PASSABLE;
}
```

在 Network.Option 层，判断一个操作选项是否为"牌库动作"（Deck Action）。TRADEABLE 是四种牌库动作关键字之一（与 FORGE、PREPARE、BACON_DUO_PASSABLE 并列）。当卡牌的 PowerKeyword 为 TRADEABLE 时，该选项被识别为交易动作。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORGE | 2785 | Network.cs IsDeckActionOption 中同组的牌库动作关键词——"锻造" |
| FORGED | 3011 | FORGE 完成后的状态标记 |
| PREPARE | 4354 | Network.cs IsDeckActionOption 中同组的牌库动作关键词——"准备" |
| BACON_DUO_PASSABLE | 3178 | Network.cs IsDeckActionOption 中同组的牌库动作关键词——战场双打传递 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不可交易 |
| 1 | 可交易——手牌中可消耗 1 点法力值将其洗入牌库并抽一张牌 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 69 | 全部 value=1（布尔型关键词）；64 条 isPowerKeywordTag，13 条 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_TRADE`，本地化文本键 `GLOBAL_KEYWORD_TRADE_TEXT` |
| SUBSET_RULE | 6 | 全部按 tagId=1720 min=0 max=0 筛选（排除 TRADEABLE 卡牌的子集） |
