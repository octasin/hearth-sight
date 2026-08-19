# LETTUCE_EQUIPMENT_TIER (2494)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 379 records (CARD_TAG.json) | `_query_card_tag.py` → 379 cards
>
> 🔵 客户端可验证（GetTag 存在）

## 机制

LETTUCE_EQUIPMENT_TIER 标记佣兵装备的稀有度等级。客户端在 `CollectionUtils.PopulateCardNameData()` 中读取此 tag，将值写入 `CARD_NAME_DATA_1` 以驱动 UI 显示。

触发条件：当实体是佣兵装备（`IsLettuceEquipment()` 返回 true）时，读取 LETTUCE_EQUIPMENT_TIER；否则读取 LETTUCE_ABILITY_TIER（2493）。两者的值都写入同一个 UI 字段 `CARD_NAME_DATA_1`（2890），推测由该字段驱动卡牌名称 UI（名称装饰、颜色等——具体渲染逻辑在此文档代码块之外）。

此 tag 的值来自 dbf 静态配置——379 张佣兵装备卡牌全部配置为值 4。值得注意的是 tag 名为 "TIER" 暗示多等级，但 dbf 中全部 379 条记录值均为 4，推测当前版本所有佣兵装备处于同一等级，或其他等级值由非 dbf 渠道控制。此行为的具体机制客户端代码未暴露。写入方推测在服务端（dbf 导入时设置），客户端只读。

## 代码引用

### CollectionUtils.cs — PopulateCardNameData (行: 1455-1471)

```csharp
public static void PopulateCardNameData(EntityDef entityDef, CardDataModel cardDataModel)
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

此消费代码将 LETTUCE_EQUIPMENT_TIER 的值转发到 CARD_NAME_DATA_1（2890），推测由下游 UI 组件读取用于渲染卡牌名称装饰。

### GAME_TAG.cs — 枚举定义（行: 2107）

```csharp
LETTUCE_ABILITY_TIER = 2493,
LETTUCE_EQUIPMENT_TIER,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 379 | 全部值为 4（单一值），isReferenceTag: 0 |

379 条记录全部为值 4，无值分布差异。全量来自 CARD_TAG，无其他 dbf 来源。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_ABILITY_TIER | 2493 | 同一代码路径的 else 分支——佣兵技能使用此 tag 而非 LETTUCE_EQUIPMENT_TIER |
| CARD_NAME_DATA_1 | 2890 | 本 tag 的值被转发到此 tag，由后者统一驱动 UI 渲染 |

## 值语义

- 类型：整数（从代码逻辑推断为枚举——区分装备稀有度等级）
- dbf 中所有 379 条记录值均为 4，客户端代码无写入逻辑
- 写入方推测由服务端在 dbf 导入时设置，客户端只读
