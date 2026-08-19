# BACON_SUBSET_NAGA (2272)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 115 records (CARD_TAG 104 + SUBSET_RULE 11) | `_query_card_tag.py` → 104 cards
> 🔵 客户端可验证

## 机制

BACON_SUBSET_NAGA 是酒馆战棋（Battlegrounds）中标记纳迦种族的子集 tag。它是一个布尔分类标记，用于将随从归入纳迦种族组，供筛选和种族映射使用。

客户端三处消费：
1. **图鉴筛选**：`BattlegroundsGuideTile` 中按 NAGA 过滤器类型检查此 tag，决定该随从是否应显示在纳迦筛选视图中
2. **种族分类判断**：`EntityBase.HasBaconSubsetTag()` 检查所有 BACON_SUBSET_* tag，用于判断实体是否属于任何战棋子集
3. **种族映射表**：EntityBase 中的映射表将 BACON_SUBSET_NAGA 对应到 `TAG_RACE.NAGA`，用于跨种族系统的映射

BACON_SUBSET_* 是一系列酒馆战棋专用的种族分类 tag，绕过标准 `CARDRACE` (200) 的限制。104 张卡牌的值均为 1（布尔）。

## 代码引用

### BattlegroundsGuideTile.cs -- 图鉴筛选 (行: 95)

```csharp
		if ((filter & BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_TYPE_NAGA) != BattlegroundsMinionGalleryManager.GALLERY_FITLER.FILTER_NONE)
		{
			return entDef.HasTag(GAME_TAG.BACON_SUBSET_NAGA);
		}
```

在图鉴（gallery）中，当用户选择 NAGA 筛选器时，检查 EntityDef 是否有 BACON_SUBSET_NAGA tag 来决定是否显示该随从。同一方法中其他种族使用对应的 BACON_SUBSET_* tag。

### EntityBase.cs -- `HasBaconSubsetTag()` (行: 752)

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

判断实体是否属于任意酒馆战棋子集。BACON_SUBSET_NAGA 是十个检查项之一。

### EntityBase.cs -- 种族映射表 (行: 1470)

```csharp
		{
			GAME_TAG.BACON_SUBSET_NAGA,
			TAG_RACE.NAGA
		},
```

EntityBase 中的静态映射表将 BACON_SUBSET_* tag 映射到对应的 TAG_RACE 枚举值。BACON_SUBSET_NAGA 映射到 TAG_RACE.NAGA。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CARDRACE | 200 | 标准种族 tag -- BACON_SUBSET_* 是战棋专用的替代分类系统 |
| BACON_SUBSET_BEAST | 1899 | 同系列 -- 战棋野兽子集 |
| BACON_SUBSET_UNDEAD | 2347 | 同系列 -- 战棋亡灵子集 |

## 值语义

**类型**：布尔（int，仅 0/1）

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非纳迦随从 |
| 1 | 属于纳迦种族的酒馆战棋随从 |

104 张卡牌在 CARD_TAG 中设置了此 tag，值均为 1。SUBSET_RULE 中有 11 条记录使用此 tag 进行子集规则匹配。

## dbf

- **CARD_TAG**: 104 条记录（值分布：全部为 1）
- **SUBSET_RULE**: 11 条记录

tag 值在 dbf 中为静态配置，由卡牌设计时确定为纳迦种族。
