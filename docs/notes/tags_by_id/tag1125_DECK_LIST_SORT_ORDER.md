# DECK_LIST_SORT_ORDER (1125)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag, HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 279 records (CARD_TAG.json) | `_query_card_tag.py` → 279 cards

## 机制

DECK_LIST_SORT_ORDER 控制卡牌在收藏/套牌编辑界面中的排序位置。它是一个数值型 tag——值越小，卡牌在卡组列表中越靠前。

客户端消费代码在 `CollectionManager.EntityDefSortComparison()` 静态比较方法中。该方法用于对 `EntityDef`（卡牌定义）列表排序，排序逻辑为：

1. **优先按 DECK_LIST_SORT_ORDER**：读取两张卡牌的值，值小的排前面。若卡牌无此 tag，默认值为 `int.MaxValue`（排到最后）。
2. **其次按费用**：若 DECK_LIST_SORT_ORDER 相同（或都没有），按卡牌费用排序。
3. **最后按名称字母**：费用相同时按名称字母序。

CARD_TAG 中有 279 条记录，值分布为 1、2、50、100、999。最常见的值是 2（大量卡牌配置为 2），值 999 用于需要排在最后的卡牌。

此 tag 在客户端卡牌管理中作为一个纯排序辅助字段，不影响游戏内逻辑。写入方在服务端——通过 dbf 卡牌配置下发。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 279 条记录，每条记录的值即为排序权重。

### 生命周期

卡牌的静态属性——在客户端加载收藏数据时生效。对局中不相关。对局中不变化。

## 代码引用

### CollectionManager.cs — `EntityDefSortComparison()`（行：1553-1569）
```csharp
public static int EntityDefSortComparison(EntityDef entityDef1, EntityDef entityDef2)
{
    int num = entityDef1.HasTag(GAME_TAG.DECK_LIST_SORT_ORDER) 
        ? entityDef1.GetTag(GAME_TAG.DECK_LIST_SORT_ORDER) 
        : int.MaxValue;
    int num2 = entityDef2.HasTag(GAME_TAG.DECK_LIST_SORT_ORDER) 
        ? entityDef2.GetTag(GAME_TAG.DECK_LIST_SORT_ORDER) 
        : int.MaxValue;
    int num3 = num - num2;
    if (num3 != 0)
    {
        return num3;
    }
    int cost = entityDef1.GetCost();
    int cost2 = entityDef2.GetCost();
    int num4 = cost - cost2;
    if (num4 != 0)
    {
        return num4;
    }
    string name = entityDef1.GetName();
```
排序比较器先检查两张卡牌的 DECK_LIST_SORT_ORDER：有值时用该值，无值时用 `int.MaxValue`（排最后）。差值不为 0 时直接返回差值（升序）。若排序值相同或无此 tag，回退到费用排序 → 名称字母排序。

### GAME_TAG.cs — 枚举定义
```csharp
DECK_LIST_SORT_ORDER = 1125,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COST | 48 | 次级排序：DECK_LIST_SORT_ORDER 相同时回退到费用排序 |

## 值语义

**类型**：数值（排序权重）

| 值 | 含义 |
|----|------|
| 不存在 | `int.MaxValue`——无特别排序偏好，排最后 |
| 1 | 最高优先级——排在套牌列表最前面 |
| 2 | 高优先级——常见默认值，排在前列 |
| 50 | 中优先级 |
| 100 | 低优先级 |
| 999 | 最低优先级——几乎总是排最后 |
