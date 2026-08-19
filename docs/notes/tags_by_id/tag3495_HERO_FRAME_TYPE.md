# HERO_FRAME_TYPE (3495)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 55 records (CARD_TAG) | `_query_card_tag.py` → 55 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

从名称推断，HERO_FRAME_TYPE 是一个枚举型 tag，标记英雄皮肤的头像框类型。客户端在 `RewardUtils.IsShopPremiumHeroSkin()` 中通过 `DoesCardRecordHaveTag` 检查卡牌是否持有此 tag——持有即被视为高级英雄皮肤（premium hero skin）。

dbf 有 55 条 CARD_TAG 记录，值为 1/2/3 三种。值分布（24/29/2）暗示存在三种不同等级的边框，但具体每个值对应的边框样式在客户端代码中未暴露——值含义从 dbf 分布和命名推断。

代码搜索范围限定为 index 返回的 `RewardUtils.cs` 文件。此 tag 仅作为 tag 存在性检查（不关心具体值），用于判定是否为高级英雄皮肤。写入方未在客户端代码中。

### 生命周期

客户端仅检查 tag 存在性。生命周期（各英雄皮肤的 frame type 值如何分配）由服务端/dbf 控制，客户端未暴露。

## 代码引用

### RewardUtils.cs — `IsShopPremiumHeroSkin()`（行：3157）
```csharp
public static bool IsShopPremiumHeroSkin(CardDbfRecord cardRecord)
{
    return RewardUtils.DoesCardRecordHaveTag(cardRecord, GAME_TAG.HERO_FRAME_TYPE);
}
```
通过检查卡牌的 dbf 记录是否持有 HERO_FRAME_TYPE tag 来判定是否为高级英雄皮肤。`DoesCardRecordHaveTag` 遍历 `CardTagDbfRecord` 列表查找匹配的 GAME_TAG。

## dbf 数据

CARD_TAG 共 55 条记录，无 isReferenceTag。值分布：1（24 条）、2（29 条）、3（2 条）。

## 关联 tag

无明确关联 tag。

## 值语义

**类型**：枚举

| 值 | 含义 |
|----|------|
| 1 | 推测为标准高级英雄皮肤边框 |
| 2 | 推测为另一种高级边框样式（最常见，29/55） |
| 3 | 推测为特殊边框样式（仅 2 张卡牌） |

客户端代码仅检查 tag 存在性，不区分具体值。值含义从 dbf 分布推断。
