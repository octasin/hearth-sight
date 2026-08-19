# BACON_SUBSET_TOTEM (2630)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` → 4 条记录 (SUBSET_RULE.json) | `_query_card_tag.py` → 0 cards
> 🟡 部分可见

## 机制

BACON_SUBSET_TOTEM 是酒馆战棋（Battlegrounds）中的随从类型子集映射 tag。它在 `EntityBase` 的静态映射表中将 BACON_SUBSET_TOTEM 与 `TAG_RACE.TOTEM`（图腾种族）关联，推测用于战棋中按种族/子集标记和筛选随从。此 tag 仅用于 enum_only 引用场景（分类映射表），没有 HasTag/GetTag/SetTag 消费代码。

dbf 中有 4 条 SUBSET_RULE 记录（非 CARD_TAG），说明此 tag 通过子集规则表定义其在战棋中的分组行为。

## 代码引用

### EntityBase.cs — 静态种族映射表（行：1478）
```csharp
{
    GAME_TAG.BACON_SUBSET_TOTEM,
    TAG_RACE.TOTEM
}
```
此 tag 出现在 `s_baconSubsetRaceMap` 静态数组中，与 `TAG_RACE.TOTEM`（枚举值 20）配对。该映射表将 BACON_SUBSET_* 系列 tag 转换为对应的随从种族枚举值，推测供战棋酒馆中随从类型的识别和筛选使用。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SUBSET_NAGA | 2272 | 同一映射表中的相邻条目，映射到 TAG_RACE.NAGA (enum 92) |
| BACON_SUBSET_UNDEAD | 2347 | 同一映射表中的相邻条目，映射到 TAG_RACE.UNDEAD (enum 11) |
| TAG_RACE.TOTEM | (TAG_RACE enum 20) | 映射目标种族 |

## 值语义

**类型**：作为映射表的 key 使用，存在即表示映射关系，无独立值语义

值由 SUBSET_RULE dbf 表定义，具体语义由战棋酒馆的随从筛选逻辑决定。出现在映射表中即表示该随从属于图腾子集。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| SUBSET_RULE | 4 | 子集规则表记录。4 条记录中 1 条 `m_ruleIsNot: 0`（包含规则）指定 subsetId=17093、3 条 `m_ruleIsNot: 1`（排除规则）指定 subsetId=3426/19506/18647。所有记录 `m_minValue: 1, m_maxValue: 1`。 |

此 tag 不在任何卡牌的 CARD_TAG 中——它是战棋酒馆系统的内部分类 tag。
