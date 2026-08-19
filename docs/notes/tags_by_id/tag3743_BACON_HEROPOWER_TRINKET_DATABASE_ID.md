# BACON_HEROPOWER_TRINKET_DATABASE_ID (3743)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_HEROPOWER_TRINKET_DATABASE_ID 是酒馆战棋中存储在玩家英雄实体上的数值型 tag，记录该玩家英雄技能饰品（hero power trinket）的 dbf 数据库 ID。与前两个饰品槽位不同，此槽位对应的是与英雄技能关联的特殊饰品。

客户端在 PlayerLeaderboardPlayerOverlay.SetupBGTrinket 中读取此 tag，将其传给 InitTrinketActor（第三个槽位参数 m_trinketActorHeroPower）来渲染排行榜上的英雄技能饰品。

值的写入方未在客户端代码中——推测由服务端写入。

### 值的来源

推测由服务端 power 脚本写入。dbf 中无静态记录。

### 生命周期

客户端仅读取，不写入。推测对局中可能随英雄技能饰品获得/替换而变化。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `SetupBGTrinket()`（行 1104）

```csharp
int tag = this.HeroEntity.GetTag(GAME_TAG.BACON_FIRST_TRINKET_DATABASE_ID);
int tag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_SECOND_TRINKET_DATABASE_ID);
int tag3 = this.HeroEntity.GetTag(GAME_TAG.BACON_HEROPOWER_TRINKET_DATABASE_ID);
// ... SDN and alt text tags ...
return this.InitTrinketActor(ref this.m_trinketActor1, tag, tag4, tag7, tag10, tag13)
     & this.InitTrinketActor(ref this.m_trinketActor2, tag2, tag5, tag8, tag11, tag14)
     & this.InitTrinketActor(ref this.m_trinketActorHeroPower, tag3, tag6, tag9, tag12, tag15);
```

与第一饰品（tag1/tag）和第二饰品（tag2）在同一代码块中并列读取。tag3 传给 m_trinketActorHeroPower——英雄技能专用的饰品 actor。

Entity.cs 中 OnTagChanged 处理：此 tag 通过范围检查 `tag - BACON_FIRST_TRINKET_DATABASE_ID <= 2` 被覆盖（tag 差值 2 对应英雄技能槽位），触发排行榜刷新。代码与 tag3741 文档中的 Entity.cs 代码块相同。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_FIRST_TRINKET_DATABASE_ID | 3741 | 同一代码块中并列读取——三个饰品槽位组之一 |
| BACON_SECOND_TRINKET_DATABASE_ID | 3742 | 同一代码块中并列读取——三个饰品槽位组之一 |

## 值语义

**类型**：数值（dbf 数据库 ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无英雄技能饰品 |
| >0 | 对应饰品的 dbf 记录 ID |

## dbf

无记录。值由服务端运行时动态写入。
