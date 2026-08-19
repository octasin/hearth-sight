# BACON_SUBSET_QUILLBOAR (1845)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 117 records (CARD_TAG.json 107 + SUBSET_RULE.json 10) | `_query_card_tag.py` → 107 cards

## 机制

标记一张酒馆战棋卡牌属于野猪人（Quillboar）种族子集。这是酒馆战棋种族子集（BACON_SUBSET_*）tag 系列之一，每种种族有一个对应的子集 tag（BEAST、DEMON、DRAGON、ELEMENTALS、MECH、MURLOC、NAGA、PIRATE、QUILLBOAR、UNDEAD），用于在客户端中按种族筛选和分类酒馆战棋随从。

客户端有两类消费：
1. **酒馆随从画廊筛选**：BattlegroundsGuideTile 在按种族过滤画廊展示时，通过检查对应子集 tag 判断某随从是否属于选定种族。
2. **Tag 到种族映射**：EntityBase 中维护了一个 tag→TAG_RACE 的映射表，用于将 BACON_SUBSET_* tag 转换为对应的种族枚举值。

### 值的来源

服务端通过 dbf 静态配置下发。CARD_TAG 中有 107 条记录（值全部为 1），SUBSET_RULE 中有 10 条记录定义子集关系。

### 生命周期

收藏和画廊界面加载时读取。对局中不使用——此 tag 仅用于 UI 筛选和分类。

## 代码引用

### BattlegroundsGuideTile.cs — 画廊种族筛选（行：101-103）

```csharp
if ((filter & BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_TYPE_QUILLBOAR) != BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_NONE)
{
    return entDef.HasTag(GAME_TAG.BACON_SUBSET_QUILLBOAR);
}
```

在酒馆随从画廊的种族筛选功能中，当筛选条件包含野猪人时，通过检查实体是否有此 tag 判断是否应显示在筛选结果中。

### EntityBase.cs — 种族子集综合判断（行：750-752）

```csharp
public bool HasBaconSubsetTag()
{
    return this.HasTag(GAME_TAG.BACON_SUBSET_BEAST) || this.HasTag(GAME_TAG.BACON_SUBSET_DEMON) || this.HasTag(GAME_TAG.BACON_SUBSET_DRAGON) || this.HasTag(GAME_TAG.BACON_SUBSET_ELEMENTALS) || this.HasTag(GAME_TAG.BACON_SUBSET_MECH) || this.HasTag(GAME_TAG.BACON_SUBSET_MURLOC) || this.HasTag(GAME_TAG.BACON_SUBSET_NAGA) || this.HasTag(GAME_TAG.BACON_SUBSET_PIRATE) || this.HasTag(GAME_TAG.BACON_SUBSET_QUILLBOAR) || this.HasTag(GAME_TAG.BACON_SUBSET_UNDEAD);
}
```

判断实体是否属于任意酒馆战棋种族子集——只要拥有十个子集 tag 之一即返回 true。BACON_SUBSET_QUILLBOAR 是其中之一。

### EntityBase.cs — Tag 到种族映射表（行：1465-1468）

```csharp
{
    GAME_TAG.BACON_SUBSET_QUILLBOAR,
    TAG_RACE.QUILBOAR
},
```

客户端维护了一个静态映射表，将 BACON_SUBSET_* tag 映射到对应的 TAG_RACE 枚举值，供需要将子集 tag 转换为种族类型的代码使用。

### GAME_TAG.cs — 枚举定义（行：1913）

```csharp
BACON_SUBSET_QUILLBOAR = 1845,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SUBSET_DRAGON | 1591 | 并列：对应龙种族 |
| BACON_SUBSET_MURLOC | — | 并列：对应鱼人种族 |
| BACON_SUBSET_DEMON | — | 并列：对应恶魔种族 |
| BACON_SUBSET_BEAST | — | 并列：对应野兽种族 |
| BACON_SUBSET_MECH | — | 并列：对应机械种族 |
| BACON_SUBSET_PIRATE | — | 并列：对应海盗种族 |
| BACON_SUBSET_ELEMENTALS | 1688 | 并列：对应元素种族 |
| BACON_SUBSET_NAGA | 2272 | 并列：对应娜迦种族 |
| BACON_SUBSET_UNDEAD | 2347 | 并列：对应亡灵种族 |

所有十个 BACON_SUBSET_* tag 在 HasBaconSubsetTag() 中并列检查，构成酒馆战棋的完整种族分类体系。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不属于野猪人子集——在画廊筛选野猪人时不会显示该卡牌 |
| 1 | 属于野猪人子集——画廊可按野猪人筛选，映射到 TAG_RACE.QUILBOAR |
