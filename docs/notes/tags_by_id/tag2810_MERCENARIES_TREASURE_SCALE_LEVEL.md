# MERCENARIES_TREASURE_SCALE_LEVEL (2810)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🟡 部分可见 — 仅有 enum_only 引用，无 HasTag/GetTag/SetTag 消费代码

## 机制

MERCENARIES_TREASURE_SCALE_LEVEL 是一个数值 tag，用于佣兵战纪（Mercenaries）模式中记录宝藏卡牌的缩放等级。

消费代码位于 `CollectionUtils.CreateTreasureCardDataModel()` 方法中。该方法在创建宝藏卡牌的数据模型时，计算 `baseScalar + mythicScalar`（基础缩放值 + 神话缩放值），然后将结果作为此 tag 的值添加到 `cardDataModel.GameTagOverrides` 中。这个 GameTagOverride 随后会被应用于卡牌实体，使卡牌的其他 tag（通过 `ScalingTreasureCardTagDbfRecord` 配置）按比例缩放。

客户端将本 tag 写入 `GameTagOverrides` 集合，而非直接通过 SetTag 调用。写入方为客户端（CollectionUtils），但写入方式是间接的（通过 GameTagOverrides 机制）。消费端代码（GetTag/HasTag）未在客户端中发现。

### 值的来源

客户端在创建宝藏卡牌数据模型时计算。值 = `baseScalar + mythicScalar`。

### 生命周期

在宝藏卡牌生成时计算一次，之后不变——用于确定该宝藏的缩放等级，并将其他 tag 按此等级进行数值缩放。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：881）
```csharp
MERCENARIES_TREASURE_SCALE_LEVEL = 2810,
```

### CollectionUtils.cs — `CreateTreasureCardDataModel()`（行：1398-1415）
```csharp
CollectionUtils.PopluateEntityStatsToCardDataModel(cardDataModel, entityDef);
int num = baseScalar + mythicScalar;
if (num > 0)
{
    cardDataModel.GameTagOverrides.Add(new GameTagValueDataModel
    {
        GameTag = GAME_TAG.MERCENARIES_TREASURE_SCALE_LEVEL,
        Value = num
    });
    foreach (ScalingTreasureCardTagDbfRecord scalingTreasureCardTagDbfRecord in record.Tags)
    {
        cardDataModel.GameTagOverrides.Add(new GameTagValueDataModel
        {
            GameTag = (GAME_TAG)scalingTreasureCardTagDbfRecord.TagId,
            Value = entityDef.GetTag((GAME_TAG)scalingTreasureCardTagDbfRecord.TagId) + scalingTreasureCardTagDbfRecord.TagScaleValue * num,
            IsReferenceValue = scalingTreasureCardTagDbfRecord.IsReferenceTag,
```
当缩放值 > 0 时，将此 tag 和值添加为 GameTagOverride。后续 `foreach` 循环遍历 `record.Tags`（ScalingTreasureCardTagDbfRecord），使用本 tag 的值 `num` 作为乘数来缩放其他 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_6 | 7 | 同代码块中 `scalingTreasureCardTagDbfRecord.TagId` 的可能目标——宝藏缩放配置的 tag 列表由 dbf 定义而非硬编码 |

无更多可从客户端代码确认的关联 tag——缩放目标 tag 由 dbf `ScalingTreasureCardTagDbfRecord` 动态配置。

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无缩放——不添加 GameTagOverride |
| > 0 | 缩放等级——baseScalar + mythicScalar 之和，用于缩放宝藏卡牌的其他 tag 值 |

dbf 无记录——纯运行时计算的值，由 `baseScalar` 和 `mythicScalar` 参数决定。
