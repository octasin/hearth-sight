# BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN2 (3813)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN2 是酒馆战棋中第二饰品的第二字符串数据库名称（SDN2）索引。功能与第一饰品的 SDN2 (3812) 完全对称——写入第二饰品 actor 的 TAG_SCRIPT_DATA_NUM_2。

在 UpdateTrinketTags 中，从 HeroEntity 读取此值后通过 SetTag 写入第二饰品 actor 的 EntityDef，驱动排行榜上第二饰品的文本渲染。

### 值的来源

推测由服务端写入英雄实体。dbf 无记录。

### 生命周期

客户端从 HeroEntity 读取后写入饰品 actor EntityDef。原始值由服务端控制。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `SetupBGTrinket()` 读取（行 1107-1108）

```csharp
int tag7 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2);
int tag8 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN2);
int tag9 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN2);
```

从 HeroEntity 读取第二饰品的 SDN2 值（tag8）。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateTrinketTags()` 写入（行 1130-1133）

```csharp
if (this.m_trinketActor2 != null)
{
	this.m_trinketActor2.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN1));
	this.m_trinketActor2.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN2));
	this.m_trinketActor2.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN3));
	this.m_trinketActor2.GetEntityDef().SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_ALT_TEXT));
}
```

SDN2 值写入第二饰品 actor 的 TAG_SCRIPT_DATA_NUM_2。

Entity.cs 中的 OnTagChanged 处理：此 tag 通过范围检查被覆盖于 3812 的检查链中（`tag - BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2 <= 5` 同时覆盖 3812-3817）。代码与 tag3812 文档中的 Entity.cs 代码块相同。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN1 | 3806 | 同组——第二饰品的 SDN1 |
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2 | 3812 | 并列——第一饰品的 SDN2，结构对称 |
| TAG_SCRIPT_DATA_NUM_2 | 2 | 写入目标 |

## 值语义

**类型**：数值（字符串数据库索引）

| 值 | 含义 |
|----|------|
| 0 | 无 SDN2 文本 |
| >0 | 字符串表索引 |

## dbf

无记录。值为服务端运行时动态写入。
