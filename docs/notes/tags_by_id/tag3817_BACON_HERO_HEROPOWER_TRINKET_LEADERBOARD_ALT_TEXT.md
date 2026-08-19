# BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_ALT_TEXT (3817)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_ALT_TEXT 是酒馆战棋中控制英雄技能饰品是否使用替代文本的布尔型 tag。功能与前两个饰品槽位的 ALT_TEXT 对称。

在 UpdateTrinketTags 中，此值通过 SetTag 写入英雄技能饰品 actor 的 USE_ALTERNATE_CARD_TEXT (955)。

### 值的来源

推测由服务端写入英雄实体。dbf 无记录。

### 生命周期

客户端从 HeroEntity 读取后写入饰品 actor EntityDef。原始值由服务端控制。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `SetupBGTrinket()` 读取（行 1114-1117）

```csharp
int tag13 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT);
int tag14 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_ALT_TEXT);
int tag15 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_ALT_TEXT);
return this.InitTrinketActor(ref this.m_trinketActor1, tag, tag4, tag7, tag10, tag13)
     & this.InitTrinketActor(ref this.m_trinketActor2, tag2, tag5, tag8, tag11, tag14)
     & this.InitTrinketActor(ref this.m_trinketActorHeroPower, tag3, tag6, tag9, tag12, tag15);
```

从 HeroEntity 读取英雄技能饰品的 ALT_TEXT 值（tag15）。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateTrinketTags()` 写入（行 1137-1142）

```csharp
if (this.m_trinketActorHeroPower != null)
{
	this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN1));
	this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN2));
	this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN3));
	this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_ALT_TEXT));
}
```

ALT_TEXT 值写入 USE_ALTERNATE_CARD_TEXT (955)。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT | 3815 | 并列——第一饰品的 ALT_TEXT，结构对称 |
| USE_ALTERNATE_CARD_TEXT | 955 | 写入目标 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 使用默认描述文本 |
| 1 | 使用 SDN 提供的替代描述 |

## dbf

无记录。值为服务端运行时动态写入。
