# BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2 (3812)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2 是酒馆战棋中第一饰品的第二字符串数据库名称（SDN2）索引。与 SDN1 (3805) 功能对称——SDN1 写入 TAG_SCRIPT_DATA_NUM_1（对应卡牌描述模板中的 $1），SDN2 写入 TAG_SCRIPT_DATA_NUM_2（对应 $2），为饰品排行榜文本渲染提供第二个文本参数。

在 UpdateTrinketTags 中，客户端从 HeroEntity 读取此 SDN2 值，通过 SetTag 写入第一饰品 actor 的 EntityDef 的 TAG_SCRIPT_DATA_NUM_2。这些 tag 一起驱动卡片文本渲染系统在排行榜上显示饰品的完整描述文本。

在 Entity.cs 的 OnTagChanged 中，此 tag 通过范围检查 `tag - BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2 > 5` 被覆盖（覆盖 SDN2/SDN3/ALT_TEXT 组 3812-3815）。

### 值的来源

推测由服务端写入英雄实体。dbf 无记录。

### 生命周期

客户端从 HeroEntity 读取后写入饰品 actor EntityDef。原始值由服务端控制。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `SetupBGTrinket()` 读取（行 1107-1117）

```csharp
int tag7 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2);
int tag8 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN2);
int tag9 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN2);
// ...
return this.InitTrinketActor(ref this.m_trinketActor1, tag, tag4, tag7, tag10, tag13)
     & this.InitTrinketActor(ref this.m_trinketActor2, tag2, tag5, tag8, tag11, tag14)
     & this.InitTrinketActor(ref this.m_trinketActorHeroPower, tag3, tag6, tag9, tag12, tag15);
```

从 HeroEntity 读取第一饰品的 SDN2 值（tag7），传给 InitTrinketActor 作为第三个参数。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateTrinketTags()` 写入（行 1121-1126）

```csharp
if (this.m_trinketActor1 != null)
{
	this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1));
	this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2));
	this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3));
	this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT));
}
```

SDN2 值通过 SetTag 写入 TAG_SCRIPT_DATA_NUM_2（对应卡牌描述模板 $2）。

### Entity.cs — OnTagChanged 范围检查（行 1147）

```csharp
if (tag - GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2 > 5)
{
	if (tag != GAME_TAG.DIVINE_SHIELD_DAMAGE)
	{
		if (tag != GAME_TAG.ADDITIONAL_HERO_POWER_ENTITY_1)
		{
			return;
		}
```

SDN2 到 SDN2+5 范围覆盖了 3812-3817（SDN2/SDN3/ALT_TEXT 及其他），tag 在此范围内时触发相关 UI 更新。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1 | 3805 | 同组——第一饰品的 SDN1，写入 TAG_SCRIPT_DATA_NUM_1 |
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3 | 4218 | 同组——第一饰品的 SDN3，写入 TAG_SCRIPT_DATA_NUM_3 |
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT | 3815 | 同组——第一饰品的替代文本开关 |
| TAG_SCRIPT_DATA_NUM_2 | 2 | 写入目标——SDN2 值写入此 tag 供卡片文本渲染 |

## 值语义

**类型**：数值（字符串数据库索引）

| 值 | 含义 |
|----|------|
| 0 | 无 SDN2 文本 |
| >0 | 字符串表索引，渲染时查找对应本地化文本 |

## dbf

无记录。值为服务端运行时动态写入。
