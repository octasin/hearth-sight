# BACON_SUBSET_UNDEAD (2347)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 147 records (CARD_TAG.json 137 + SUBSET_RULE.json 10) | `_query_card_tag.py` → 137 cards
> 🔵 客户端可验证

## 机制

BACON_SUBSET_UNDEAD 是酒馆战棋（Battlegrounds）中标记"亡灵"随从的类型标签。它属于 BACON_SUBSET 系列 tag 之一，服务端将其设为 1 来标记某张战棋随从属于亡灵种族。

客户端通过 `HasTag(GAME_TAG.BACON_SUBSET_UNDEAD)` 读取此 tag，用于两个场景：
1. **种族分类映射**：在 `EntityBase.cs` 中，`BACON_SUBSET_UNDEAD` 被映射到 `TAG_RACE.UNDEAD`（亡灵种族枚举），这是客户端内部统一处理种族逻辑的基础映射表。
2. **战棋随从画廊筛选**：在 `BattlegroundsGuideTile.cs` 中，当玩家在战棋指南界面按"亡灵"筛选项过滤时，客户端检查实体是否持有此 tag。

此 tag 的值由 dbf 数据静态配置：137 张战棋卡牌在 `CARD_TAG.json` 中标记为 `BACON_SUBSET_UNDEAD = 1`，另有 10 条 `SUBSET_RULE.json` 规则通过子集系统控制归属（含正向规则 `m_ruleIsNot=0` 和排除规则 `m_ruleIsNot=1`，排除规则用于从亡灵子集中移除特定卡牌）。写入方未在客户端代码中——客户端只读取此 tag，不写入。

### 值的来源

值由 dbf 静态配置主导：`CARD_TAG.json` 中 137 张卡牌直接标注此 tag 为 1；`SUBSET_RULE.json` 中 10 条规则通过子集系统间接控制归属（含正向规则和排除规则）。运行时服务端根据这些配置设置实体 tag 值。

### 生命周期

对局开始前由服务端根据 dbf 配置写入，对局中不变。客户端仅在需要判断种族时读取。

## 代码引用

### EntityBase.cs — `HasBaconSubsetTag()`（行：752）

```csharp
public bool HasBaconSubsetTag()
{
    return this.HasTag(GAME_TAG.BACON_SUBSET_BEAST)
        || this.HasTag(GAME_TAG.BACON_SUBSET_DEMON)
        || this.HasTag(GAME_TAG.BACON_SUBSET_DRAGON)
        || this.HasTag(GAME_TAG.BACON_SUBSET_ELEMENTALS)
        || this.HasTag(GAME_TAG.BACON_SUBSET_MECH)
        || this.HasTag(GAME_TAG.BACON_SUBSET_MURLOC)
        || this.HasTag(GAME_TAG.BACON_SUBSET_NAGA)
        || this.HasTag(GAME_TAG.BACON_SUBSET_PIRATE)
        || this.HasTag(GAME_TAG.BACON_SUBSET_QUILLBOAR)
        || this.HasTag(GAME_TAG.BACON_SUBSET_UNDEAD);
}
```

判断实体是否拥有任意一个 BACON_SUBSET 标签（即是否为战棋种族随从）。BACON_SUBSET_UNDEAD 是 OR 链中的一员。

### EntityBase.cs — TAG_RACE 映射表（行：1474）

```csharp
{
    GAME_TAG.BACON_SUBSET_UNDEAD,
    TAG_RACE.UNDEAD
},
```

将 `BACON_SUBSET_UNDEAD` tag 映射到 `TAG_RACE.UNDEAD`（亡灵种族枚举），用于客户端内部的种族统一查询。类似的映射项覆盖所有战棋种族（野兽、恶魔、龙、元素、机械、鱼人、纳迦、海盗、野猪人、图腾）。

### BattlegroundsGuideTile.cs — 画廊筛选（行：105）

```csharp
return (filter & BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_TYPE_UNDEAD)
    != BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_NONE
    && entDef.HasTag(GAME_TAG.BACON_SUBSET_UNDEAD);
```

战棋随从画廊界面中，当筛选器包含"亡灵"类型时，检查实体定义是否持有 `BACON_SUBSET_UNDEAD` tag 以决定是否在画廊中展示该随从。同一方法中，纳迦、海盗、野猪人等种族使用相同模式检查各自的 BACON_SUBSET tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SUBSET_BEAST | 1905 | 同系列——战棋野兽子集标记 |
| BACON_SUBSET_DEMON | 1903 | 同系列——战棋恶魔子集标记 |
| BACON_SUBSET_DRAGON | 1591 | 同系列——战棋龙子集标记 |
| BACON_SUBSET_ELEMENTALS | 1688 | 同系列——战棋元素子集标记 |
| BACON_SUBSET_MECH | 1907 | 同系列——战棋机械子集标记 |
| BACON_SUBSET_MURLOC | 1901 | 同系列——战棋鱼人子集标记 |
| BACON_SUBSET_NAGA | 2272 | 同系列——战棋纳迦子集标记 |
| BACON_SUBSET_PIRATE | 1909 | 同系列——战棋海盗子集标记 |
| BACON_SUBSET_QUILLBOAR | 1845 | 同系列——战棋野猪人子集标记 |
| TAG_RACE | 200 | 被映射到的种族枚举——BACON_SUBSET_UNDEAD → TAG_RACE.UNDEAD |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 该战棋随从属于亡灵种族 |
| 0 或不存在 | 不属于亡灵 |

## dbf

- **CARD_TAG.json**：137 条记录，全部值为 1（标记 137 张战棋卡牌为亡灵子集）
- **SUBSET_RULE.json**：10 条规则，通过子集系统控制亡灵归属（含正向规则 tag=2347 min=1 max=1 和排除规则 m_ruleIsNot=1）
