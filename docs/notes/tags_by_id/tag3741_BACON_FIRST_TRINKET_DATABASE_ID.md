# BACON_FIRST_TRINKET_DATABASE_ID (3741)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_FIRST_TRINKET_DATABASE_ID 是酒馆战棋中存储在玩家英雄实体上的数值型 tag，记录该玩家第一个饰品的 dbf 数据库 ID（database ID）。客户端通过此 ID 查找对应的饰品 actor 预制体并渲染到排行榜界面上。

在 PlayerLeaderboardPlayerOverlay 的 SetupBGTrinket 方法中，客户端从 HeroEntity 读取此 tag 的值，将其传给 InitTrinketActor 方法来创建饰品显示对象。

在 Entity.cs 的 OnTagChanged 处理链中，当此 tag 的值变化时（tag 差值在 0-2 范围内，对应第一/第二/英雄技能三个饰品槽位），触发 PlayerLeaderboardManager 刷新排行榜。

此 tag 与 BACON_SECOND_TRINKET_DATABASE_ID (3742) 和 BACON_HEROPOWER_TRINKET_DATABASE_ID (3743) 构成一组，分别对应战棋玩家的三个饰品槽位。

值的写入方未在客户端代码中——推测由服务端在玩家选择/获得饰品后将对应的 dbf 记录 ID 写入英雄实体。

### 值的来源

推测由服务端 power 脚本在玩家获得饰品时写入英雄实体。dbf 中无记录——此 tag 的值是运行时由服务端动态设置的，非静态 dbf 配置。

### 生命周期

客户端仅读取（GetTag），不写入。推测值在对局中可能变化——当玩家替换/升级饰品时，服务端可能更新此 tag。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `SetupBGTrinket()`（行 1102）

```csharp
int tag = this.HeroEntity.GetTag(GAME_TAG.BACON_FIRST_TRINKET_DATABASE_ID);
int tag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_SECOND_TRINKET_DATABASE_ID);
int tag3 = this.HeroEntity.GetTag(GAME_TAG.BACON_HEROPOWER_TRINKET_DATABASE_ID);
int tag4 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1);
int tag5 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN1);
int tag6 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN1);
// ... additional SDN and alt text tags ...
return this.InitTrinketActor(ref this.m_trinketActor1, tag, tag4, tag7, tag10, tag13) & this.InitTrinketActor(ref this.m_trinketActor2, tag2, tag5, tag8, tag11, tag14) & this.InitTrinketActor(ref this.m_trinketActorHeroPower, tag3, tag6, tag9, tag12, tag15);
```

在排行榜覆盖层的 SetupBGTrinket 方法中，从 HeroEntity 读取第一个饰品的 dbf ID，连同其 SDN (string database name) 和 alt text 参数一并传给 InitTrinketActor 创建饰品显示。三个饰品槽位（trinketActor1/2/HeroPower）的读取模式完全一致。

### Entity.cs — OnTagChanged 处理链中的范围检查（行 1111）

```csharp
if (tag - GAME_TAG.BACON_FIRST_TRINKET_DATABASE_ID > 2)
{
	if (tag - GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1 > 2)
	{
		return;
	}
}
else
{
	PlayerLeaderboardManager playerLeaderboardManager3 = PlayerLeaderboardManager.Get();
```

在 Entity 的 OnTagChanged 处理中，通过范围检查（tag - BACON_FIRST_TRINKET_DATABASE_ID <= 2）判断变化的 tag 是否属于第一饰品槽位组（3741-3743），若是则刷新排行榜。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SECOND_TRINKET_DATABASE_ID | 3742 | 同一代码块中相邻读取——第二饰品槽位的 dbf ID |
| BACON_HEROPOWER_TRINKET_DATABASE_ID | 3743 | 同一代码块中相邻读取——英雄技能饰品槽位的 dbf ID |
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1 | 3805 | 同一 InitTrinketActor 调用中作为参数传入——第一饰品的第一个 SDN 文本标识 |

## 值语义

**类型**：数值（dbf 数据库 ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无饰品（未获得或未选择） |
| >0 | 对应饰品的 dbf 记录 ID——客户端用此 ID 查找饰品预制体 |

dbf 中无静态记录——值由服务端运行时动态分配。

## dbf

无记录。此 tag 的值是运行时由服务端动态写入英雄实体的 dbf ID 引用，非静态 CARD_TAG 配置。
