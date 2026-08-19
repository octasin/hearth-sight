# BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN3 (4220)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 是 Battlegrounds 英雄技能饰物（Trinket）在排行榜上的第三个外观变体 ID。与前两个饰物槽位的 SDN3 tag（4218、4219）结构相同，针对英雄技能栏位的饰物。

`PlayerLeaderboardPlayerOverlay.UpdateTrinketTags()` 从英雄实体读取此 tag 的值，映射到 `m_trinketActorHeroPower` 的 `TAG_SCRIPT_DATA_NUM_3`。饰物 actor 使用此值渲染英雄技能饰物的外观。

在 `Entity` 的 tag 变更处理中，此 tag 与 4218、4219 一起通过范围检查被集中处理。

写入方未在客户端代码中。推测由服务端在对局中设置。无 dbf 记录——纯运行时 tag。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `InitTrinketActors()`（行：1113）

```csharp
int tag12 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN3);
```

从英雄实体读取英雄技能饰物的 SDN3 值。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateTrinketTags()`（行：1141）

```csharp
this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN3));
```

将英雄实体的 SDN3 值复制到英雄技能饰物 actor 的 EntityDef，映射为 `TAG_SCRIPT_DATA_NUM_3`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3 | 4218 | 同系列——首件饰物的 SDN3 |
| BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN3 | 4219 | 同系列——第二件饰物的 SDN3 |
| TAG_SCRIPT_DATA_NUM_3 | 4 | 写入目标——SDN3 值被 SetTag 到此 tag 上供 actor 使用 |

## 值语义

**类型**：数值（外观变体 ID）

| 值 | 含义 |
|----|------|
| 0 | 无 SDN3 外观变体 |
| >0 | 英雄技能饰物的 SDN 外观 ID |

## dbf

无 dbf 记录——纯运行时 tag。
