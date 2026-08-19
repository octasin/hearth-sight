# BACON_SUBSET_BEAST (1594)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 147 records (CARD_TAG 137 + SUBSET_RULE 10) | `_query_card_tag.py` → 137 cards

## 机制

标记一张酒馆战棋（Battlegrounds）卡牌属于"野兽"子集。客户端有两类消费场景：

1. **图鉴筛选**：`BattlegroundsGuideTile.cs` 的 `DoesEntityHaveSubsetTagForFilter` 方法根据图鉴界面选择的种族筛选项，检查实体定义（EntityDef）是否拥有对应的子集 tag。选择"野兽"筛选项时，检查 BACON_SUBSET_BEAST；选择"全部"筛选项时，通过 `HasBaconSubsetTag()`（EntityBase.cs:750）检查实体是否有任意子集 tag；选择"中立"筛选项时，检查实体没有任意子集 tag。

2. **种族映射**：`EntityBase.cs` 的 `s_raceSubsetToRaceTable` 静态字典将子集 tag 映射到标准种族枚举。BACON_SUBSET_BEAST 映射到 `TAG_RACE.BEAST`。`GetRacesForTrinket()` 方法遍历该字典，检查实体拥有的所有子集 tag 并转换为种族列表，用于饰品（trinket）种族匹配。

该 tag 是 BACON_SUBSET_* 系列（~12 个）之一，每个对应一种酒馆战棋随从类型。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 137 条记录，全部值为 1（布尔标记）。SUBSET_RULE 中有 10 条记录，用于定义酒馆战棋子集规则（包含/排除含此 tag 的卡牌）。写入方未在客户端代码中，具体下发逻辑由服务端控制。

### 生命周期

卡牌初始化时由服务端设置，对局中不变。客户端仅读取，不修改。具体设置时机未在客户端代码中暴露。

## 代码引用

### BattlegroundsGuideTile.cs — `DoesEntityHaveSubsetTagForFilter()`（行：59-106）

```csharp
private bool DoesEntityHaveSubsetTagForFilter(EntityDef entDef, BattlegroundsMinionGalleryManager.GALLERY_FITLER filter)
{
    if ((filter & BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_TYPE_ALL) != BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_NONE)
    {
        return true;
    }
    if ((filter & BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_TYPE_NEUTRAL) != BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_NONE)
    {
        return !entDef.HasBaconSubsetTag();
    }
    if ((filter & BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_TYPE_BEAST) != BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_NONE)
    {
        return entDef.HasTag(GAME_TAG.BACON_SUBSET_BEAST);
    }
    if ((filter & BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_TYPE_DEMON) != BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_NONE)
    {
        return entDef.HasTag(GAME_TAG.BACON_SUBSET_DEMON);
    }
    // ... 其余种族检查类似
    return (filter & BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_TYPE_UNDEAD) != BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_NONE
        && entDef.HasTag(GAME_TAG.BACON_SUBSET_UNDEAD);
}
```

酒馆战棋图鉴界面的种族筛选逻辑：检查 EntityDef 上的对应子集 tag 来决定该卡牌是否匹配当前筛选项。

### EntityBase.cs — `HasBaconSubsetTag()`（行：750-753）

```csharp
public bool HasBaconSubsetTag()
{
    return this.HasTag(GAME_TAG.BACON_SUBSET_BEAST) || this.HasTag(GAME_TAG.BACON_SUBSET_DEMON)
        || this.HasTag(GAME_TAG.BACON_SUBSET_DRAGON) || this.HasTag(GAME_TAG.BACON_SUBSET_ELEMENTALS)
        || this.HasTag(GAME_TAG.BACON_SUBSET_MECH) || this.HasTag(GAME_TAG.BACON_SUBSET_MURLOC)
        || this.HasTag(GAME_TAG.BACON_SUBSET_NAGA) || this.HasTag(GAME_TAG.BACON_SUBSET_PIRATE)
        || this.HasTag(GAME_TAG.BACON_SUBSET_QUILLBOAR) || this.HasTag(GAME_TAG.BACON_SUBSET_UNDEAD);
}
```

判断实体是否拥有任意酒馆战棋子集 tag。用于图鉴"中立"筛选项的反向检查。

### EntityBase.cs — `s_raceSubsetToRaceTable` 静态字典（行：1431-1480）

```csharp
private static readonly Dictionary<GAME_TAG, TAG_RACE> s_raceSubsetToRaceTable = new Dictionary<GAME_TAG, TAG_RACE>
{
    { GAME_TAG.BACON_SUBSET_ALL, TAG_RACE.ALL },
    { GAME_TAG.BACON_SUBSET_DRAGON, TAG_RACE.DRAGON },
    { GAME_TAG.BACON_SUBSET_MURLOC, TAG_RACE.MURLOC },
    { GAME_TAG.BACON_SUBSET_DEMON, TAG_RACE.DEMON },
    { GAME_TAG.BACON_SUBSET_BEAST, TAG_RACE.BEAST },
    { GAME_TAG.BACON_SUBSET_MECH, TAG_RACE.MECHANICAL },
    { GAME_TAG.BACON_SUBSET_PIRATE, TAG_RACE.PIRATE },
    { GAME_TAG.BACON_SUBSET_ELEMENTALS, TAG_RACE.ELEMENTAL },
    { GAME_TAG.BACON_SUBSET_QUILLBOAR, TAG_RACE.QUILBOAR },
    { GAME_TAG.BACON_SUBSET_NAGA, TAG_RACE.NAGA },
    { GAME_TAG.BACON_SUBSET_UNDEAD, TAG_RACE.UNDEAD },
    { GAME_TAG.BACON_SUBSET_TOTEM, TAG_RACE.TOTEM }
};
```

子集 tag 到标准种族的静态映射表。BACON_SUBSET_BEAST 映射到 `TAG_RACE.BEAST`。

### EntityBase.cs — `GetRacesForTrinket()`（行：1066-1084）

```csharp
private List<TAG_RACE> GetRacesForTrinket()
{
    List<TAG_RACE> list = new List<TAG_RACE>();
    foreach (KeyValuePair<GAME_TAG, TAG_RACE> keyValuePair in EntityBase.s_raceSubsetToRaceTable)
    {
        GAME_TAG key = keyValuePair.Key;
        if (this.HasTag(key))
        {
            if (key == GAME_TAG.BACON_SUBSET_ALL)
            {
                list.Clear();
                list.Add(TAG_RACE.ALL);
                break;
            }
            TAG_RACE value = keyValuePair.Value;
            list.Add(value);
        }
    }
    return list = this.SortRaceList(list);
}
```

该方法遍历 `s_raceSubsetToRaceTable` 字典，检查实体拥有的所有子集 tag 并转换为对应的 `TAG_RACE` 列表。若实体有 BACON_SUBSET_ALL，则直接返回 `TAG_RACE.ALL`。此方法用于饰品（trinket）系统的种族匹配。

### GAME_TAG.cs — 枚举定义（行：1905）

```csharp
BACON_SUBSET_BEAST,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SUBSET_DEMON | 1587 | 同系列 BACON_SUBSET_* tag，HasBaconSubsetTag() 中并列检查 |
| BACON_SUBSET_DRAGON | 1588 | 同上 |
| BACON_SUBSET_ELEMENTALS | 1589 | 同上 |
| BACON_SUBSET_MECH | 1595 | 同上 |
| BACON_SUBSET_MURLOC | 1599 | 同上 |
| BACON_SUBSET_NAGA | 1600 | 同上 |
| BACON_SUBSET_PIRATE | 1596 | 同上 |
| BACON_SUBSET_QUILLBOAR | 1605 | 同上 |
| BACON_SUBSET_UNDEAD | 1607 | 同上 |
| BACON_SUBSET_ALL | 1586 | 同系列，s_raceSubsetToRaceTable 中映射到 TAG_RACE.ALL |
| BACON_SUBSET_TOTEM | 1606 | 同系列，s_raceSubsetToRaceTable 中映射到 TAG_RACE.TOTEM |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 该卡牌属于酒馆战棋野兽子集 |
| 0 / 未设置 | 不属于野兽子集 |

所有 137 条 CARD_TAG 记录值均为 1。
