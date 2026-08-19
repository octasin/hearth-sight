# BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3 (4218)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 存储 Battlegrounds 中英雄首个饰物（Trinket）的第三个外观变体 ID（SDN = Skin Display Number）。客户端不写入此 tag——从英雄实体读出后，将其值写入饰物 actor 的 `TAG_SCRIPT_DATA_NUM_3`（2889），供饰物卡图渲染引擎选择对应外观。

**读取发生两个阶段**：

1. **初始化**（`SetupBGTrinket`）：排行榜玩家 overlay 初始化时，从英雄实体一次性读取全部饰物的 SDN1/SDN2/SDN3/ALT_TEXT 共 12 个 tag。首件饰物以 `cardId`（database ID）+ `trinketSDN1` + `trinketSDN2` + `trinketSDN3` + `trinketAltText` 五个参数传入 `InitTrinketActor`，该方法加载饰物卡牌的 Def、克隆 EntityDef，将四个值分别写入 `TAG_SCRIPT_DATA_NUM_1`（2）、`TAG_SCRIPT_DATA_NUM_2`（3）、`TAG_SCRIPT_DATA_NUM_3`（2889）、`USE_ALTERNATE_CARD_TEXT`（955），再用此 EntityDef 构建 actor。
2. **运行时更新**（`UpdateTrinketTags`）：对局中饰物 actor 已存在时，直接从英雄实体重新读取 SDN 值，覆盖写入 actor EntityDef 上相同的四个目标 tag。初始化与更新写入的目标 tag 完全一致。

在 `Entity.HandleTagChange()` 的 tag 变更分发链中，此 tag 作为范围分界点：`tag - 4218 > 2`（即 `tag > 4220`）将 SDN3 系列（4218-4220）与任务奖励系列（4223+）分开。SDN3 标签变更时不触发排行榜 tile 通知，无特殊 UI 响应。

**写入方未在客户端代码中**。从名称和读取模式推测，服务端在对局中动态设置此值——可能对应饰物的不同外观阶段或升级状态。无 dbf 记录，纯运行时 tag。

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `SetupBGTrinket()`（行：1102-1117）

```csharp
int tag = this.HeroEntity.GetTag(GAME_TAG.BACON_FIRST_TRINKET_DATABASE_ID);
int tag2 = this.HeroEntity.GetTag(GAME_TAG.BACON_SECOND_TRINKET_DATABASE_ID);
int tag3 = this.HeroEntity.GetTag(GAME_TAG.BACON_HEROPOWER_TRINKET_DATABASE_ID);
int tag4 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1);
int tag5 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN1);
int tag6 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN1);
int tag7 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2);
int tag8 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN2);
int tag9 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN2);
int tag10 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3);
int tag11 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN3);
int tag12 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN3);
int tag13 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT);
int tag14 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_ALT_TEXT);
int tag15 = this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_ALT_TEXT);
return this.InitTrinketActor(ref this.m_trinketActor1, tag, tag4, tag7, tag10, tag13) &
       this.InitTrinketActor(ref this.m_trinketActor2, tag2, tag5, tag8, tag11, tag14) &
       this.InitTrinketActor(ref this.m_trinketActorHeroPower, tag3, tag6, tag9, tag12, tag15);
```

饰物初始化时一次性读取全部 15 个 tag。此 tag 作为 `tag10` 传入 `InitTrinketActor`，是第一件饰物的 SDN3 参数。

### PlayerLeaderboardPlayerOverlay.cs — `InitTrinketActor()`（行：1181-1186）

```csharp
EntityDef entityDef = fullDef.EntityDef.Clone();
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, trinketSDN1);
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, trinketSDN2);
entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, trinketSDN3);
entityDef.SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, trinketAltText);
this.SetupActor(actor, null, null, fullDef, entityDef, 0, 0);
```

SDN3 值在此被写入克隆 EntityDef 的 `TAG_SCRIPT_DATA_NUM_3`（2889）。饰物 actor 基于此 EntityDef 构建，通过 `TAG_SCRIPT_DATA_NUM_3` 的值确定渲染哪个外观变体。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateTrinketTags()`（行：1121-1128）

```csharp
public void UpdateTrinketTags()
{
    if (this.m_trinketActor1 != null)
    {
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1,
            this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1));
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2,
            this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2));
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3,
            this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3));
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT,
            this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT));
    }
    // ... 同理处理 m_trinketActor2 和 m_trinketActorHeroPower
}
```

运行时更新路径：从英雄实体重新读取 SDN3，覆盖写入已存在的饰物 actor 的 EntityDef。写入目标与初始化阶段一致（`TAG_SCRIPT_DATA_NUM_3`）。`UpdateTrinketTags` 的存在说明 SDN3 值可能在对局中发生变化（推测饰物升级/替换导致外观切换）。

### Entity.cs — `HandleTagChange()`（行：1180-1196）

```csharp
else if (tag != GAME_TAG.SUPPRESS_IMMOLATE_VISUAL_FOR_OPPONENT)
{
    if (tag - GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3 > 2)
    {
        if (tag - GAME_TAG.BACON_HERO_QUEST_REWARD_SDN1 > 5)
        {
            return;
        }
        PlayerLeaderboardManager playerLeaderboardManager4 = PlayerLeaderboardManager.Get();
        if (playerLeaderboardManager4 == null)
        {
            return;
        }
        playerLeaderboardManager4.NotifyPlayerTileEvent(
            base.GetTag(GAME_TAG.PLAYER_ID),
            PlayerLeaderboardManager.PlayerTileEvent.QUEST_REWARD_TAG_UPDATE, true);
        return;
    }
}
```

SDN3 系列 tag 在此用作范围边界。`tag - 4218 > 2` 即 `tag > 4220`：当变更的 tag 是 4218/4219/4220 时，条件为 false，内层分支被跳过——SDN3 标签变更不触发排行榜 tile 通知（无需特殊 UI 响应）。变更的 tag 落在 4223+ 范围时（`tag - 4423 ≤ 5`），则通知排行榜管理器刷新任务奖励显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1 | 3805 | 同饰物，第一外观变体。`SetupBGTrinket` 中同时读取，映射到 `TAG_SCRIPT_DATA_NUM_1` |
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2 | 3812 | 同饰物，第二外观变体。映射到 `TAG_SCRIPT_DATA_NUM_2` |
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT | 3815 | 同饰物，控制是否使用替代卡牌文本。映射到 `USE_ALTERNATE_CARD_TEXT` |
| BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN3 | 4219 | 第二件饰物的 SDN3。同一方法中按相同模式处理 |
| BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN3 | 4220 | 英雄技能饰物的 SDN3。同一方法中按相同模式处理 |
| BACON_FIRST_TRINKET_DATABASE_ID | 3741 | 首件饰物的 dbf ID，与 SDN 值一起在 `SetupBGTrinket` 中读取 |
| TAG_SCRIPT_DATA_NUM_3 | 2889 | 写入目标——SDN3 值被复制到此 tag 供饰物 actor 渲染 |
| TAG_SCRIPT_DATA_NUM_1 | 2 | 写入目标——SDN1 值的对应映射 |
| TAG_SCRIPT_DATA_NUM_2 | 3 | 写入目标——SDN2 值的对应映射 |
| USE_ALTERNATE_CARD_TEXT | 955 | 写入目标——ALT_TEXT 值的对应映射 |

## 值语义

**类型**：数值（外观变体 ID）

| 值 | 含义 |
|----|------|
| 0 | 推测：无 SDN3 外观变体，使用默认外观 |
| >0 | 特定 SDN 外观变体 ID，写入 `TAG_SCRIPT_DATA_NUM_3` 后驱动饰物卡图渲染 |

值的写入方未在客户端代码中。推测由服务端在对局中设置。

## dbf

无 dbf 记录——纯运行时 tag，推测由服务端在对局中动态设置。
