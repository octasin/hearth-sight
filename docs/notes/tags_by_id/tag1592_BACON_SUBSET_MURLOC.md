# BACON_SUBSET_MURLOC (1592)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 137 records (CARD_TAG 127 + SUBSET_RULE 10) | `_query_card_tag.py` → 127 cards
> 🔵 客户端可验证

## 机制

此 tag 是酒馆战棋种族子集（BACON_SUBSET）标签系统的一部分，标记一张卡牌属于鱼人种族。与 BACON_SUBSET_DRAGON（1591）等 9 个同系列 tag 共用完全相同的代码消费模式。

客户端在三处消费：

1. **`EntityBase.HasBaconSubsetTag()`**（行 752）：聚合检查全部 10 个 BACON_SUBSET tag，任一匹配即返回 true。
2. **`EntityBase.s_raceSubsetToRaceTable`**（行 1442）：将 `BACON_SUBSET_MURLOC` 映射到 `TAG_RACE.MURLOC`。
3. **`BattlegroundsGuideTile`**（行 91）：画廊 UI 按鱼人种族过滤时检查 `EntityDef` 上的此 tag。

详细代码引用见 BACON_SUBSET_DRAGON (1591) 文档——全部 10 个 BACON_SUBSET tag 共享相同的代码消费逻辑。

## 代码引用

### EntityBase.cs — `HasBaconSubsetTag()`（行：750-753）

```csharp
public bool HasBaconSubsetTag()
{
    return this.HasTag(GAME_TAG.BACON_SUBSET_BEAST) || this.HasTag(GAME_TAG.BACON_SUBSET_DEMON) || this.HasTag(GAME_TAG.BACON_SUBSET_DRAGON) || this.HasTag(GAME_TAG.BACON_SUBSET_ELEMENTALS) || this.HasTag(GAME_TAG.BACON_SUBSET_MECH) || this.HasTag(GAME_TAG.BACON_SUBSET_MURLOC) || this.HasTag(GAME_TAG.BACON_SUBSET_NAGA) || this.HasTag(GAME_TAG.BACON_SUBSET_PIRATE) || this.HasTag(GAME_TAG.BACON_SUBSET_QUILLBOAR) || this.HasTag(GAME_TAG.BACON_SUBSET_UNDEAD);
}
```

### EntityBase.cs — `s_raceSubsetToRaceTable`（行：1431-1457）

```csharp
private static readonly Dictionary<GAME_TAG, TAG_RACE> s_raceSubsetToRaceTable = new Dictionary<GAME_TAG, TAG_RACE>
{
    { GAME_TAG.BACON_SUBSET_ALL, TAG_RACE.ALL },
    { GAME_TAG.BACON_SUBSET_DRAGON, TAG_RACE.DRAGON },
    { GAME_TAG.BACON_SUBSET_MURLOC, TAG_RACE.MURLOC },
    { GAME_TAG.BACON_SUBSET_DEMON, TAG_RACE.DEMON },
    ...
};
```

### BattlegroundsGuideTile.cs — 画廊过滤（行：89-92）

```csharp
if ((filter & BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_TYPE_MURLOC) != BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_NONE)
{
    return entDef.HasTag(GAME_TAG.BACON_SUBSET_MURLOC);
}
```

### GAME_TAG.cs — 枚举定义（行：1901）

```csharp
BACON_SUBSET_MURLOC,
```

枚举值为连续定义（1591 DRAGON, 1592 MURLOC, 1593 DEMON...）。

## 关联 tag

参见 BACON_SUBSET_DRAGON (1591) 的关联 tag 表——全部 10 个 BACON_SUBSET tag 共享同一代码逻辑和种族映射表。

## 值语义

**类型**：布尔（分类标记）

| 值 | 含义 |
|----|------|
| 0 | 非鱼人种族 |
| 1 | 属于鱼人种族 |

**dbf**：137 条记录（CARD_TAG 127 + SUBSET_RULE 10）。所有 CARD_TAG 值均为 1。SUBSET_RULE 定义鱼人子集的包含/排除规则。
