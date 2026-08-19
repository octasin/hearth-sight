# LETTUCE_ABILITY_TIER (2493)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 495 records (CARD_TAG.json) | `_query_card_tag.py` → 495 cards
> 🔵 客户端可验证

## 机制

LETTUCE_ABILITY_TIER 存储佣兵战纪（Mercenaries/Lettuce）模式中佣兵技能的等级（Tier）。每个佣兵技能有 1-5 级，等级越高效果越强。此 tag 记录当前技能的等级数值。

客户端在 `CollectionUtils.PopulateCardNameData()` 中读取此 tag，将技能等级写入卡牌名称数据的 `CARD_NAME_DATA_1` tag（通过 `GameTagOverrides`），用于 UI 显示技能等级信息。

如果实体是佣兵装备（Equipment）而非技能，则读取 `LETTUCE_EQUIPMENT_TIER`（装备等级）而非此 tag。

### 值的来源

495 张佣兵技能卡牌在 `CARD_TAG.json` 中配置了此 tag，值分布：
- 等级 5：490 张（绝大多数满级技能）
- 等级 1：2 张
- 等级 2、3、4：各 1 张

这个分布表明 `CARD_TAG.json` 中存储的推测是技能的最高等级（满级配置），而非当前对局中的实际等级。实际对局中的技能等级由佣兵养成进度决定（服务端逻辑，客户端未暴露），但此 tag 在 dbf 中的值代表技能的满级状态。

### 生命周期

对局开始前由服务端根据 dbf 和佣兵养成进度写入实际等级，对局中可能因技能升级而变化（推测）。客户端在构建卡牌名称数据时读取此 tag。

## 代码引用

### CollectionUtils.cs — `PopulateCardNameData()`（行：1464）

```csharp
public static void PopulateCardNameData(EntityDef entityDef,
    CardDataModel cardDataModel)
{
    int tag;
    if (entityDef.IsLettuceEquipment())
    {
        tag = entityDef.GetTag(GAME_TAG.LETTUCE_EQUIPMENT_TIER);
    }
    else
    {
        tag = entityDef.GetTag(GAME_TAG.LETTUCE_ABILITY_TIER);
    }
    cardDataModel.GameTagOverrides.Add(new GameTagValueDataModel
    {
        GameTag = GAME_TAG.CARD_NAME_DATA_1,
        Value = tag
    });
}
```

在构建卡牌名称数据模型时，先判断实体是佣兵装备还是技能。如果是技能（else 分支），读取 `LETTUCE_ABILITY_TIER`；如果是装备，读取 `LETTUCE_EQUIPMENT_TIER`。读取到的等级值被包装为 `GameTagValueDataModel`，覆盖到 `CARD_NAME_DATA_1` tag 上，供后续 UI 使用。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_EQUIPMENT_TIER | 2494 | 同方法中的兄弟分支——技能用 ABILITY_TIER，装备用 EQUIPMENT_TIER |
| CARD_NAME_DATA_1 | 2890 | 被覆盖的目标 tag——ABILITY_TIER 的值最终写入此 tag 供 UI 显示 |

## 值语义

**类型**：数值（技能等级 1-5）

| 值 | 含义 |
|----|------|
| 1 | 技能 1 级（基础） |
| 2 | 技能 2 级 |
| 3 | 技能 3 级 |
| 4 | 技能 4 级 |
| 5 | 技能 5 级（最高级/满级，490 张卡牌的 dbf 配置值） |

## dbf

- **CARD_TAG.json**：495 条记录，值分布为 5(490张)、1(2张)、2(1张)、3(1张)、4(1张)。绝大多数卡牌配置为最高等级 5。无其他 dbf 来源。
