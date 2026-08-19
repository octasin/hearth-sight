# COLLECTIONMANAGER_FILTER_MANA_EVEN (956)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 2 records (CARD_TAG) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证

## 机制

COLLECTIONMANAGER_FILTER_MANA_EVEN 是一个布尔型标记 tag，用于收藏管理器的卡牌筛选——标记某张卡牌在"仅偶数法力值"筛选条件下是否可见。

EntityBase 中提供了一个属性 `IsCollectionManagerFilterManaCostByEven`，直接读取此 tag 值（`GetTag != 0` 即返回 true）。当此 tag 存在时，该卡牌在收藏界面中会通过"偶数法力值"筛选器的检查。

与 COLLECTIONMANAGER_FILTER_MANA_ODD (957) 配对，两者构成收藏管理器的奇偶法力值筛选系统。2 张卡牌在 CARD_TAG 中预设了此 tag（值均为 1）。

### 值的来源

卡牌数据中静态预设（CARD_TAG，2 张卡牌）。此 tag 不在对局中使用——纯 UI/收藏系统的标签。

### 生命周期

- **写入**：卡牌模板中静态预设（不变化）
- **读取**：收藏管理器筛选时
- **对局中**：不使用——仅影响收藏界面筛选

## 代码引用

### EntityBase.cs — 筛选属性（行：1314-1319）

```csharp
public bool IsCollectionManagerFilterManaCostByEven
{
    get
    {
        return this.GetTag(GAME_TAG.COLLECTIONMANAGER_FILTER_MANA_EVEN) != 0;
    }
}
```

**消费方式**：GetTag 读取值，非零即视为通过偶数筛选。这是唯一的消费点——通过 EntityBase 的属性暴露给收藏管理器使用。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 2 | 2 张卡牌（cardId: 47693, 111686），值均为 1 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| COLLECTIONMANAGER_FILTER_MANA_ODD | 957 | 配对 tag——奇偶筛选的另一半。EntityBase 中相邻定义，筛选逻辑对称 |

## 值语义

**类型**：布尔型标记（收藏系统标签）

| 值 | 含义 |
|----|------|
| 0（无 tag） | 不受偶数筛选影响（默认） |
| 1（有 tag） | 通过偶数法力值筛选——在收藏界面中"仅偶数"筛选项下可见 |

dbf 2 条记录（CARD_TAG），值均为 1。此 tag 不在对局中使用。
