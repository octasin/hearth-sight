# BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN2 (3814)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN2 是酒馆战棋中英雄技能饰品的第二字符串数据库名称（SDN2）索引。与第一/第二饰品的 SDN2 对称——写入英雄技能饰品 actor 的 TAG_SCRIPT_DATA_NUM_2。

在 UpdateTrinketTags 中，从 HeroEntity 读取此值后通过 SetTag 写入 m_trinketActorHeroPower 的 EntityDef。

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
// ... SDN3 and alt text ...
return this.InitTrinketActor(ref this.m_trinketActor1, tag, tag4, tag7, tag10, tag13)
     & this.InitTrinketActor(ref this.m_trinketActor2, tag2, tag5, tag8, tag11, tag14)
     & this.InitTrinketActor(ref this.m_trinketActorHeroPower, tag3, tag6, tag9, tag12, tag15);
```

从 HeroEntity 读取英雄技能饰品的 SDN2 值（tag9），传给 InitTrinketActor。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateTrinketTags()` 写入（行 1137-1140）

```csharp
if (this.m_trinketActorHeroPower != null)
{
	this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN1));
	this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN2));
	this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN3));
	this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_ALT_TEXT));
}
```

SDN2 值写入英雄技能饰品 actor 的 TAG_SCRIPT_DATA_NUM_2。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN1 | 3807 | 同组——英雄技能饰品的 SDN1 |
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
