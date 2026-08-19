# HAS_SIGNATURE_QUALITY (2589)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 9 files, 12 call sites
> `_query_dbf_tag.py` → 514 records (CARD_TAG.json 513 + SUBSET_RULE.json 1) | `_query_card_tag.py` → 513 cards
>
> 🔵 客户端可验证（HasTag 存在）

## 机制

HAS_SIGNATURE_QUALITY 标记一张卡牌是否拥有"异画"（Signature）品质版本。这是炉石传说品质系统的基础设施 tag——客户端在 9 个文件中检查此 tag，决定卡牌展示、收集、奖励等环节中是否应将品质降级处理。

核心消费模式是品质降级链：当系统要展示某品质（如 SIGNATURE）的卡牌时，检查卡牌是否有对应的 HAS_*_QUALITY tag。如果没有，则将品质降级到下一级。完整降级链为：

```
DIAMOND → (无 HAS_DIAMOND_QUALITY?) → SIGNATURE
SIGNATURE → (无 HAS_SIGNATURE_QUALITY?) → GOLDEN
```

此模式出现在以下 7 个消费点（共 9 处下降级链引用）：
- **EntityBase.GetPremiumType()**：实体的核心品质判定方法——决定实体实际展示哪个品质
- **AbsDeckPickerTrayDisplay**：套牌选择界面——决定卡牌展示品质
- **DisplayCardsInToolip**：tooltip 中的卡牌显示
- **QuestProgressUI**：任务奖励卡牌展示
- **RelatedCardsTray**：关联卡牌展示

其余消费点：
- **CollectionManager.InitImpl()**：收集系统初始化——扫描所有 CARD_TAG 中包含 HAS_DIAMOND_QUALITY / HAS_SIGNATURE_QUALITY 的记录，注册对应品质的收集卡牌条目。同时将未知品质 tag 报告为错误
- **RewardUtils.TryGetValidCardFromCardId()**：奖励验证——通过 `GameDbf.GetIndex().GetCardHasTag()` 检查 DB ID 是否有此 tag，以判断奖励卡牌是否为有效的高品质奖励
- **AlphaTool**：内部工具——批量生成卡牌图片时检查品质
- **Cheats**：调试作弊——验证卡牌品质操作的有效性

dbf 中有 513 条 CARD_TAG 记录（全部值 1）+ 1 条 SUBSET_RULE 记录。客户端仅读取此 tag，写入方推测在服务端（dbf 配置，仅配置了对应品质版本的卡牌才有此 tag）。

## 代码引用

### EntityBase.cs — GetPremiumType 品质降级链（行: 167-178）

```csharp
public TAG_PREMIUM GetPremiumType()
{
    TAG_PREMIUM tag_PREMIUM = (TAG_PREMIUM)this.GetTag(GAME_TAG.PREMIUM);
    if (tag_PREMIUM == TAG_PREMIUM.DIAMOND && !this.HasTag(GAME_TAG.HAS_DIAMOND_QUALITY))
    {
        tag_PREMIUM = TAG_PREMIUM.SIGNATURE;
    }
    if (tag_PREMIUM == TAG_PREMIUM.SIGNATURE && !this.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY))
    {
        tag_PREMIUM = TAG_PREMIUM.GOLDEN;
    }
    return tag_PREMIUM;
}
```

实体品质判定的核心方法：PREMIUM tag 指示期望品质，但通过 HAS_SIGNATURE_QUALITY / HAS_DIAMOND_QUALITY 验证卡牌是否实际拥有该品质版本。无此 tag 则降级。

### CollectionManager.cs — InitImpl 收集初始化（行: 3691-3747）

```csharp
List<CardTagDbfRecord> list = GameDbf.CardTag.GetRecords().FindAll(delegate(CardTagDbfRecord record)
{
    GAME_TAG tagId2 = (GAME_TAG)record.TagId;
    return tagId2 == GAME_TAG.HAS_DIAMOND_QUALITY || tagId2 == GAME_TAG.HAS_SIGNATURE_QUALITY;
});
// ... 遍历记录，按 tagId 判断 premium 类型
foreach (CardTagDbfRecord cardTagDbfRecord in list)
{
    // ...
    TAG_PREMIUM premium = TAG_PREMIUM.NORMAL;
    GAME_TAG tagId = (GAME_TAG)cardTagDbfRecord.TagId;
    if (tagId != GAME_TAG.HAS_DIAMOND_QUALITY)
    {
        if (tagId != GAME_TAG.HAS_SIGNATURE_QUALITY)
        {
            Debug.LogError("CollectionManager::InitImpl - Unknown card quality level");
        }
        else
        {
            premium = TAG_PREMIUM.SIGNATURE;
        }
    }
    else
    {
        premium = TAG_PREMIUM.DIAMOND;
    }
    this.RegisterCard(entityDef2, text2, premium);
}
```

收集系统初始化时，扫描所有 HAS_DIAMOND/SIGNATURE_QUALITY 的 CARD_TAG 记录，为对应卡牌注册高品质收集条目。

### AbsDeckPickerTrayDisplay.cs — 套牌选择品质判定（行: 1083-1093）

```csharp
TAG_PREMIUM premium = TAG_PREMIUM.GOLDEN;
DefLoader defLoader = DefLoader.Get();
if (defLoader != null)
{
    EntityDef entityDef = defLoader.GetEntityDef(cardId);
    bool flag = entityDef.HasTag(GAME_TAG.HAS_DIAMOND_QUALITY);
    bool flag2 = entityDef.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY);
    if (flag && this.m_premiumPriority[key] >= this.m_premiumPriority[TAG_PREMIUM.DIAMOND])
    {
        premium = TAG_PREMIUM.DIAMOND;
    }
    // ...
}
```

套牌选择界面根据卡牌是否拥有品质 tag 和用户偏好，决定展示哪种品质。

### DisplayCardsInToolip.cs — Tooltip 卡牌品质降级（行: 100-108）

```csharp
TAG_PREMIUM tag_PREMIUM = entity.GetPremiumType();
if (tag_PREMIUM == TAG_PREMIUM.DIAMOND && !fullDef.EntityDef.HasTag(GAME_TAG.HAS_DIAMOND_QUALITY))
{
    tag_PREMIUM = TAG_PREMIUM.SIGNATURE;
}
if (tag_PREMIUM == TAG_PREMIUM.SIGNATURE && !fullDef.EntityDef.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY))
{
    tag_PREMIUM = TAG_PREMIUM.GOLDEN;
}
```

Tooltip 展示卡牌时的品质降级链，与 EntityBase.GetPremiumType() 相同模式。

### RelatedCardsTray.cs — 关联卡牌品质降级（行: 76-87）

```csharp
if (premium == TAG_PREMIUM.DIAMOND || premium == TAG_PREMIUM.SIGNATURE)
{
    EntityDef entityDef = DefLoader.Get().GetEntityDef(cardID);
    if (premium == TAG_PREMIUM.DIAMOND && !entityDef.HasTag(GAME_TAG.HAS_DIAMOND_QUALITY))
    {
        premium = TAG_PREMIUM.SIGNATURE;
    }
    else if (premium == TAG_PREMIUM.SIGNATURE && !entityDef.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY))
    {
        premium = TAG_PREMIUM.GOLDEN;
    }
}
```

关联卡牌展示时的品质降级链（仅处理 DIAMOND/SIGNATURE 降级，与 GetPremiumType 略有不同——NORMAL 品质不走此路径）。

### RelatedCardsTray.cs — AddFabledBundledCard 品质降级（行: 101-112）

```csharp
public void AddFabledBundledCard(string cardID, TAG_PREMIUM premium, 
    bool offsetCardNameForRunes, CollectionDeckTileActor.GhostedState ghostedState)
{
    if (premium == TAG_PREMIUM.DIAMOND || premium == TAG_PREMIUM.SIGNATURE)
    {
        EntityDef entityDef = DefLoader.Get().GetEntityDef(cardID);
        if (premium == TAG_PREMIUM.DIAMOND && !entityDef.HasTag(GAME_TAG.HAS_DIAMOND_QUALITY))
        {
            premium = TAG_PREMIUM.SIGNATURE;
        }
        if (premium == TAG_PREMIUM.SIGNATURE && !entityDef.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY))
        {
            premium = TAG_PREMIUM.GOLDEN;
        }
    }
    // ...
}
```

`AddFabledBundledCard` 中同样的降级链模式，用于传说捆绑卡牌展示。与 `AddRelatedCard` 的降级逻辑完全一致。

### QuestProgressUI.cs — 品质降级（行: 386-391, 行: 476-481）

```csharp
// UpdateRewardCard 中（行 386-391）：
TAG_PREMIUM tag_PREMIUM2 = entity.GetPremiumType();
tag_PREMIUM2 = CardPortraitQuality.PremiumGreaterOrEqual(tag_PREMIUM, tag_PREMIUM2) 
    ? tag_PREMIUM : tag_PREMIUM2;
if (tag_PREMIUM2 == TAG_PREMIUM.SIGNATURE && !entityDef.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY))
{
    tag_PREMIUM2 = TAG_PREMIUM.GOLDEN;
}

// 另一方法中（行 476-481）——相同降级模式：
TAG_PREMIUM tag_PREMIUM2 = CardPortraitQuality.PremiumGreaterOrEqual(tag_PREMIUM, premiumType) 
    ? tag_PREMIUM : premiumType;
if (tag_PREMIUM2 == TAG_PREMIUM.SIGNATURE && !entityDef.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY))
{
    tag_PREMIUM2 = TAG_PREMIUM.GOLDEN;
}
```

QuestProgressUI 中两处独立方法都使用相同品质降级链，两个调用点已在此展示。

### RewardUtils.cs — 奖励验证（行: 3234）

```csharp
bool cardHasTag = GameDbf.GetIndex().GetCardHasTag(relatedCardDbId, GAME_TAG.HAS_SIGNATURE_QUALITY);
bool cardHasTag2 = GameDbf.GetIndex().GetCardHasTag(relatedCardDbId, GAME_TAG.HAS_DIAMOND_QUALITY);
if (!cardHasTag && !cardHasTag2)
{
    card = null;
    return false;
}
```

通过 dbf 索引直接查询 DB ID 是否有品质 tag，用于验证奖励卡牌是否有效。

### AlphaTool.cs — 批量生成图片（行: 3186）

```csharp
if (entityDef.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY))
{
    jobs.Add(new AlphaTool.BatchImageJob(text, TAG_PREMIUM.SIGNATURE, false, "4"));
}
```

内部工具检查 tag 决定是否需要生成 SIGNATURE 品质的卡牌图片。

### Cheats.cs — 作弊调试（行: 15144）

```csharp
if (tag_PREMIUM == TAG_PREMIUM.SIGNATURE && !GameUtils.GetCardHasTag(text, GAME_TAG.HAS_SIGNATURE_QUALITY))
{
    UIStatus.Get().AddError("card " + text + " does not have a signature version", -1f);
    return false;
}
```

作弊命令验证目标卡牌是否实际拥有 SIGNATURE 品质。

### GAME_TAG.cs — 枚举定义（行: 467）

```csharp
HAS_DIAMOND_QUALITY = 1932,
HAS_SIGNATURE_QUALITY = 2589,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 513 | 全部值为 1（布尔语义——"有此 tag 即有该品质版本"），isReferenceTag: 0 |
| SUBSET_RULE | 1 | m_tagId: 2589, m_minValue: 1, m_maxValue: 1, m_subsetId: 19581 |

513 条 CARD_TAG 记录对应 513 张拥有异画版本的卡牌，全部值为 1。另有 1 条 SUBSET_RULE（规则类型 1 = "包含"），用于子集筛选。总记录数 514（CARD_TAG 513 + SUBSET_RULE 1）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HAS_DIAMOND_QUALITY | 1932 | 同一品质系统的并列 tag——所有检查 HAS_SIGNATURE_QUALITY 的位置都同时检查 HAS_DIAMOND_QUALITY，两者构成品质降级链 |
| PREMIUM | 12 | 上游驱动 tag——PREMIUM 指示期望品质，HAS_SIGNATURE_QUALITY 验证该品质版本是否存在 |

## 值语义

- 类型：布尔（所有 dbf 值均为 1，代码只检查 `HasTag` 存在性）
- 值 = 1：卡牌拥有异画品质版本
- 值 = 0 或无此 tag：卡牌无 SIGNATURE 品质，展示时降级到 GOLDEN
- 写入方推测在服务端（dbf 配置时设置），客户端只读
