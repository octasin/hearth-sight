# BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT (3815)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT 是酒馆战棋中控制第一饰品是否使用替代文本的布尔型 tag。与 SDN1/SDN2/SDN3 不同——后者传入具体的文本内容，而此 tag 控制是否启用替代文本渲染路径。

在 UpdateTrinketTags 中，客户端从 HeroEntity 读取此值，通过 SetTag 写入第一饰品 actor 的 USE_ALTERNATE_CARD_TEXT (955) tag。当此值为真时，饰品卡牌使用替代卡牌描述文本而非默认描述——这允许不同玩家看到各自饰品的定制文本。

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

ALT_TEXT 值（tag13）作为 InitTrinketActor 的第五个参数传入。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateTrinketTags()` 写入（行 1121-1128）

```csharp
if (this.m_trinketActor1 != null)
{
	this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1));
	this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2));
	this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3));
	this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT));
}
```

ALT_TEXT 值通过 SetTag 写入 USE_ALTERNATE_CARD_TEXT (955)，控制饰品卡牌是否使用替代文本描述。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1 | 3805 | 同组——ALT_TEXT 控制是否使用 SDN 文本替代默认描述 |
| USE_ALTERNATE_CARD_TEXT | 955 | 写入目标——ALT_TEXT 值写入此 tag 触发替代文本渲染 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 使用默认卡牌描述文本 |
| 1 | 使用替代文本——由 SDN1/SDN2/SDN3 提供的定制描述 |

## dbf

无记录。值为服务端运行时动态写入。
