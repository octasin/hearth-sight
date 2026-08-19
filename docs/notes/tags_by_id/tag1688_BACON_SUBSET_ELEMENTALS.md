# BACON_SUBSET_ELEMENTALS (1688)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 131 records (CARD_TAG.json 121, SUBSET_RULE.json 10) | `_query_card_tag.py` → 121 cards
> 🔵 客户端可验证（HasTag）

## 机制

此 tag 是酒馆战棋（Battlegrounds）中"元素"种族的子集标记。它是一个布尔值 tag，标记某张卡牌属于元素种族体系。

主要用途有三类：

**种族归属查询**：`EntityBase.HasBaconSubsetTag()` 方法将十个 BACON_SUBSET_* tag 聚合为一个"是否属于任何酒馆战棋子集"的判断。调用方在客户端代码中未在本 tag 的 index 覆盖范围内确认。

**种族映射**：`EntityBase` 中维护了一个静态映射表，将 BACON_SUBSET_* tag 映射到对应的 `TAG_RACE`（种族枚举）。此 tag 映射到 `TAG_RACE.ELEMENTAL`，用于将酒馆战棋子集体系与传统种族体系桥接。

**随从图鉴过滤**：`BattlegroundsGuideTile` 中，酒馆战棋随从图鉴按种族过滤时，通过 HasTag 检查实体是否属于对应子集，决定是否在过滤后的列表中展示。

值的来源：dbf 中 121 张卡在 CARD_TAG 中配置 `value=1`，另有 10 条 `SUBSET_RULE` 记录定义子集规则（其中 3 条 `m_ruleIsNot: 1` 表示排除——该规则从子集中排除带此 tag 的实体，即定义"非元素"子集）。推测值由服务端在实体初始化时下发，客户端只读取。index 中未见 SetTag 引用，推测对局中值不变化——但这一判断仅基于 index 未返回写入调用，客户端代码中可能存在未覆盖的间接写入路径。

## 代码引用

### EntityBase.cs — `HasBaconSubsetTag()`（行：752）

```csharp
public bool HasBaconSubsetTag()
{
    return this.HasTag(GAME_TAG.BACON_SUBSET_BEAST) || this.HasTag(GAME_TAG.BACON_SUBSET_DEMON) || this.HasTag(GAME_TAG.BACON_SUBSET_DRAGON) || this.HasTag(GAME_TAG.BACON_SUBSET_ELEMENTALS) || this.HasTag(GAME_TAG.BACON_SUBSET_MECH) || this.HasTag(GAME_TAG.BACON_SUBSET_MURLOC) || this.HasTag(GAME_TAG.BACON_SUBSET_NAGA) || this.HasTag(GAME_TAG.BACON_SUBSET_PIRATE) || this.HasTag(GAME_TAG.BACON_SUBSET_QUILLBOAR) || this.HasTag(GAME_TAG.BACON_SUBSET_UNDEAD);
}
```

聚合方法——任意一个 BACON_SUBSET_* tag 存在即返回 true。不区分具体种族，仅判断实体是否属于酒馆战棋子集体系。

### EntityBase.cs — BACON_SUBSET 到 TAG_RACE 映射表（行：1462）

```csharp
{
    GAME_TAG.BACON_SUBSET_ELEMENTALS,
    TAG_RACE.ELEMENTAL
},
```

此条目位于 `EntityBase` 中的一个静态映射表内，将酒馆战棋子集 tag 映射到对应的传统种族枚举。此 tag 对应 `TAG_RACE.ELEMENTAL`。

### BattlegroundsGuideTile.cs — 图鉴过滤（行：83）

```csharp
if ((filter & BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_TYPE_ELEMENTAL) != BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_NONE)
{
    return entDef.HasTag(GAME_TAG.BACON_SUBSET_ELEMENTALS);
}
```

酒馆战棋随从图鉴中，当用户选择按元素种族过滤时，通过此 tag 判断实体是否属于元素子集，决定是否在图鉴中展示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SUBSET_BEAST | 1682 | 同级子集 tag，覆盖野兽种族 |
| BACON_SUBSET_DEMON | 1683 | 同级子集 tag，覆盖恶魔种族 |
| BACON_SUBSET_DRAGON | 1684 | 同级子集 tag，覆盖龙种族 |
| BACON_SUBSET_MECH | 1685 | 同级子集 tag，覆盖机械种族 |
| BACON_SUBSET_MURLOC | 1686 | 同级子集 tag，覆盖鱼人种族 |
| BACON_SUBSET_NAGA | 1689 | 同级子集 tag，覆盖娜迦种族 |
| BACON_SUBSET_PIRATE | 1690 | 同级子集 tag，覆盖海盗种族 |
| BACON_SUBSET_QUILLBOAR | 1691 | 同级子集 tag，覆盖野猪人种族 |
| BACON_SUBSET_UNDEAD | 2134 | 同级子集 tag，覆盖亡灵种族 |
| TAG_RACE.ELEMENTAL | 18 | 通过 EntityBase 映射表与此 tag 桥接 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0（无此 tag） | 实体不属于酒馆战棋元素子集 |
| 1（有此 tag） | 实体属于酒馆战棋元素子集 |

dbf 中 121 张卡全部配置为 `value=1`，另有 10 条 SUBSET_RULE 记录：其中 3 条 `m_ruleIsNot: 1` 表示排除（子集规则从集合中排除有此 tag 的实体，即定义"非元素"子集），7 条直接指定包含。所有 CARD_TAG 记录和 SUBSET_RULE 中的 tag 值均为 1。
