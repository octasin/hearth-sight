# BACON_SUBSET_ALL (3436)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

BACON_SUBSET_ALL 是 Battlegrounds 种族子集标记系统中的"全种族"标记。当一个实体持有此 tag 时，`GetRacesForTrinket()` 方法直接将种族列表清空并设为 `TAG_RACE.ALL`，表示该实体被视为属于所有种族。

此 tag 定义在 `EntityBase.cs` 的 `s_raceSubsetToRaceTable` 字典中，将 GAME_TAG 枚举值映射到 TAG_RACE 枚举值。BACON_SUBSET_ALL 映射到 `TAG_RACE.ALL`，是这套映射中唯一不指向具体种族的条目——它覆盖所有其他子集标记，一旦命中即返回 ALL。

代码搜索范围限定为 index 返回的 `EntityBase.cs` 文件。`GetRacesForTrinket()` 是发现的唯一消费点；是否在 `GetRacesForNonTrinket()` 或其他种族判定方法中使用，在客户端代码中未发现。

### s_raceSubsetToRaceTable 完整映射

字典中 BACON_SUBSET_* 系列 tag 将实体标记为属于特定种族。BACON_SUBSET_ALL 的特殊处理在于 `GetRacesForTrinket()` 中对它的判断：遇到 BACON_SUBSET_ALL 时，清空已收集的种族列表并置为 `TAG_RACE.ALL`，然后 `break` 跳出循环——不再检查其他子集标记。这是一种短路逻辑。

dbf 无记录，此 tag 为纯运行时 tag。写入方未在客户端代码中，推测由服务端在 Battlegrounds 对局中为特定饰品（trinket）实体设置。

### 生命周期

客户端仅读取（`HasTag` + `==` 比较），无 SetTag 调用。生命周期（何时设置、是否在对局中动态变化）由服务端控制，客户端未暴露。

## 代码引用

### EntityBase.cs — `GetRacesForTrinket()`（行：1074）
```csharp
if (key == GAME_TAG.BACON_SUBSET_ALL)
{
    list.Clear();
    list.Add(TAG_RACE.ALL);
    break;
}
```
在遍历 `s_raceSubsetToRaceTable` 时，若实体持有 BACON_SUBSET_ALL，清空已有种族列表，添加 `TAG_RACE.ALL` 后立即跳出循环。这是"全种族"标记的短路处理逻辑。

### EntityBase.cs — `s_raceSubsetToRaceTable` 字典定义（行：1434）
```csharp
private static readonly Dictionary<GAME_TAG, TAG_RACE> s_raceSubsetToRaceTable = new Dictionary<GAME_TAG, TAG_RACE>
{
    {
        GAME_TAG.BACON_SUBSET_ALL,
        TAG_RACE.ALL
    },
    {
        GAME_TAG.BACON_SUBSET_DRAGON,
        TAG_RACE.DRAGON
    },
    {
        GAME_TAG.BACON_SUBSET_MURLOC,
        TAG_RACE.MURLOC
    },
    // ... 共 13 个条目，涵盖所有种族
    {
        GAME_TAG.BACON_SUBSET_TOTEM,
        TAG_RACE.TOTEM
    }
};
```
字典将 GAME_TAG 枚举值映射到 TAG_RACE 枚举值。BACON_SUBSET_ALL 映射到 `TAG_RACE.ALL`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SUBSET_DRAGON | 2621 | 同一字典条目，映射到 TAG_RACE.DRAGON |
| BACON_SUBSET_MURLOC | 2622 | 同一字典条目，映射到 TAG_RACE.MURLOC |
| BACON_SUBSET_DEMON | 2623 | 同一字典条目，映射到 TAG_RACE.DEMON |
| BACON_SUBSET_BEAST | 2624 | 同一字典条目，映射到 TAG_RACE.BEAST |
| BACON_SUBSET_MECH | 2625 | 同一字典条目，映射到 TAG_RACE.MECHANICAL |
| BACON_SUBSET_PIRATE | 2626 | 同一字典条目，映射到 TAG_RACE.PIRATE |
| BACON_SUBSET_ELEMENTALS | 2627 | 同一字典条目，映射到 TAG_RACE.ELEMENTAL |
| BACON_SUBSET_QUILLBOAR | 2628 | 同一字典条目，映射到 TAG_RACE.QUILBOAR |
| BACON_SUBSET_NAGA | 2629 | 同一字典条目，映射到 TAG_RACE.NAGA |
| BACON_SUBSET_UNDEAD | 2631 | 同一字典条目，映射到 TAG_RACE.UNDEAD |
| BACON_SUBSET_TOTEM | 2630 | 同一字典条目，映射到 TAG_RACE.TOTEM |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 / 未设置 | 推测按具体 BACON_SUBSET_* tag 判定种族——代码在 HasTag 为 false 时走正常遍历逻辑 |
| 1 | 实体被视为所有种族（TAG_RACE.ALL），覆盖其他子集标记 |

从客户端代码只能推断布尔语义。HasTag 调用检查存在性，未发现多值使用。`TAG_RACE.ALL` 的具体游戏效果（如是否能吃到所有种族 buff）由服务端规则决定，客户端代码未展示。
