# BACON_SECOND_TRINKET_DATABASE_ID (3742)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BACON_SECOND_TRINKET_DATABASE_ID 是酒馆战棋中存储在玩家英雄实体上的数值型 tag，记录该玩家第二个饰品的 dbf 数据库 ID。功能与 BACON_FIRST_TRINKET_DATABASE_ID (3741) 完全对称——区别仅在于对应不同的饰品槽位。

客户端在 PlayerLeaderboardPlayerOverlay.SetupBGTrinket 中读取此 tag，将其传给 InitTrinketActor（第二个槽位参数）来渲染排行榜上的第二饰品。

值的写入方未在客户端代码中——推测由服务端在玩家获得第二饰品时将对应 dbf ID 写入英雄实体。

### 值的来源

推测由服务端 power 脚本写入。dbf 中无静态记录——值为运行时动态设置。

### 生命周期

客户端仅读取，不写入。推测对局中可能随饰品获得/替换而变化。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `SetupBGTrinket()`（行 1103）

```csharp
int tag = this.HeroEntity.GetTag(GAME_TAG.BACON_FIRST_TRINKET_DATABASE_ID);
int tag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_SECOND_TRINKET_DATABASE_ID);
int tag3 = this.HeroEntity.GetTag(GAME_TAG.BACON_HEROPOWER_TRINKET_DATABASE_ID);
// ... SDN and alt text tags ...
return this.InitTrinketActor(ref this.m_trinketActor1, tag, tag4, tag7, tag10, tag13)
     & this.InitTrinketActor(ref this.m_trinketActor2, tag2, tag5, tag8, tag11, tag14)
     & this.InitTrinketActor(ref this.m_trinketActorHeroPower, tag3, tag6, tag9, tag12, tag15);
```

与第一饰品（tag1/tag）和英雄技能饰品（tag3）在同一代码块中并列读取。tag2 作为 InitTrinketActor 的第一个参数，决定渲染哪个饰品预制体。

Entity.cs 中的 OnTagChanged 处理：此 tag 通过范围检查 `tag - BACON_FIRST_TRINKET_DATABASE_ID <= 2` 被覆盖（与 3741 共享处理逻辑），tag 值变化时触发排行榜刷新。代码与 tag3741 文档中的 Entity.cs 代码块相同。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_FIRST_TRINKET_DATABASE_ID | 3741 | 同一代码块中并列读取——第一饰品槽位 |
| BACON_HEROPOWER_TRINKET_DATABASE_ID | 3743 | 同一代码块中并列读取——英雄技能饰品槽位 |

## 值语义

**类型**：数值（dbf 数据库 ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无第二饰品 |
| >0 | 对应饰品的 dbf 记录 ID |

## dbf

无记录。值由服务端运行时动态写入。
