# BACON_SUBSET_DRAGON (1591)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 130 records (CARD_TAG 120 + SUBSET_RULE 10) | `_query_card_tag.py` → 120 cards
> 🔵 客户端可验证

## 机制

此 tag 是酒馆战棋种族子集（BACON_SUBSET）标签系统的一部分，标记一张卡牌属于龙种族。与传统 `TAG_RACE` 不同，BACON_SUBSET 是酒馆战棋专用的种族分类——一张卡牌可能同时有 `CARDRACE=DRAGON`（通用种族）和 `BACON_SUBSET_DRAGON=1`（酒馆战棋子集），两者的覆盖范围可能不完全一致（BACON_SUBSET 仅标记酒馆战棋模式中出现的随从）。与其他 9 个 BACON_SUBSET_* tag 共同构成酒馆战棋的种族分类体系。

客户端在三处消费此 tag：

1. **种族分类**（`EntityBase.HasBaconSubsetTag()`）：判断实体是否属于任意一个酒馆战棋子集种族。这是一个聚合检查——用 `||` 连接所有 10 个子集 tag，任一匹配即返回 true。用于需要判断"是否为酒馆战棋随从种族"的通用场景。

2. **种族映射**（`EntityBase.s_raceSubsetToRaceTable`）：一个静态字典将 BACON_SUBSET tag 映射到 `TAG_RACE` 枚举——`BACON_SUBSET_DRAGON` 映射到 `TAG_RACE.DRAGON`。此映射表用于将酒馆战棋子集种族转换为通用的种族枚举值。

3. **画廊过滤**（`BattlegroundsGuideTile`）：随从画廊 UI 根据选择的种族过滤器，在 `EntityDef` 上检查对应的 BACON_SUBSET tag 来决定是否显示该随从。

写入方未在客户端代码中暴露，推测由 dbf 静态配置（120 条 CARD_TAG 记录 + 10 条 SUBSET_RULE 记录，所有 CARD_TAG 值均为 1）。SUBSET_RULE 记录定义了哪些随从子集包含/排除龙种族随从。

## 代码引用

### EntityBase.cs — `HasBaconSubsetTag()`（行：750-753）

```csharp
public bool HasBaconSubsetTag()
{
    return this.HasTag(GAME_TAG.BACON_SUBSET_BEAST) || this.HasTag(GAME_TAG.BACON_SUBSET_DEMON) || this.HasTag(GAME_TAG.BACON_SUBSET_DRAGON) || this.HasTag(GAME_TAG.BACON_SUBSET_ELEMENTALS) || this.HasTag(GAME_TAG.BACON_SUBSET_MECH) || this.HasTag(GAME_TAG.BACON_SUBSET_MURLOC) || this.HasTag(GAME_TAG.BACON_SUBSET_NAGA) || this.HasTag(GAME_TAG.BACON_SUBSET_PIRATE) || this.HasTag(GAME_TAG.BACON_SUBSET_QUILLBOAR) || this.HasTag(GAME_TAG.BACON_SUBSET_UNDEAD);
}
```

聚合检查：实体有任意一个 BACON_SUBSET tag 即视为酒馆战棋随从种族实体。

### EntityBase.cs — `s_raceSubsetToRaceTable`（行：1431-1448）

```csharp
private static readonly Dictionary<GAME_TAG, TAG_RACE> s_raceSubsetToRaceTable = new Dictionary<GAME_TAG, TAG_RACE>
{
    { GAME_TAG.BACON_SUBSET_ALL, TAG_RACE.ALL },
    { GAME_TAG.BACON_SUBSET_DRAGON, TAG_RACE.DRAGON },
    { GAME_TAG.BACON_SUBSET_MURLOC, TAG_RACE.MURLOC },
    { GAME_TAG.BACON_SUBSET_DEMON, TAG_RACE.DEMON },
    { GAME_TAG.BACON_SUBSET_BEAST, TAG_RACE.BEAST },
    { GAME_TAG.BACON_SUBSET_MECH, TAG_RACE.MECHANICAL },
    ...
};
```

将 BACON_SUBSET tag 映射到标准种族枚举。包含全部 11 个映射（10 个单种族 + 1 个 ALL）。

### BattlegroundsGuideTile.cs — 画廊过滤（行：77-80）

```csharp
if ((filter & BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_TYPE_DRAGON) != BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_NONE)
{
    return entDef.HasTag(GAME_TAG.BACON_SUBSET_DRAGON);
}
```

画廊 UI 按种族过滤时，在 EntityDef 上检查对应的 BACON_SUBSET tag。

### GAME_TAG.cs — 枚举定义（行：1899）

```csharp
BACON_SUBSET_DRAGON = 1591,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SUBSET_BEAST | -- | 同组 10 个 BACON_SUBSET 种族 tag，共用同一代码逻辑 |
| BACON_SUBSET_DEMON | 1593 | 同组 |
| BACON_SUBSET_MURLOC | 1592 | 同组 |
| BACON_SUBSET_MECH | -- | 同组 |
| BACON_SUBSET_ELEMENTALS | -- | 同组 |
| BACON_SUBSET_NAGA | -- | 同组 |
| BACON_SUBSET_PIRATE | -- | 同组 |
| BACON_SUBSET_QUILLBOAR | -- | 同组 |
| BACON_SUBSET_UNDEAD | -- | 同组 |
| BACON_SUBSET_ALL | -- | 映射到 TAG_RACE.ALL，表示所有种族 |

## 值语义

**类型**：布尔（分类标记）

| 值 | 含义 |
|----|------|
| 0 | 非龙种族 |
| 1 | 属于龙种族 |

**dbf**：130 条记录（CARD_TAG 120 + SUBSET_RULE 10）。CARD_TAG 120 条记录值均为 1，标记对应卡牌为龙种族随从。SUBSET_RULE 10 条记录定义随从子集规则——包含（m_ruleIsNot=0, m_minValue=1）或排除（m_ruleIsNot=1）龙种族。
