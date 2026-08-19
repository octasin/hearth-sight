# BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN3 (4219)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 是 Battlegrounds 英雄的第二件饰物（Second Trinket）在排行榜上的第三个脚本数据参数（Script Data Num 3）。与同系列 SDN1（3806）、SDN2（3813）构成第二件饰物的外观显示参数组。

客户端在 `PlayerLeaderboardPlayerOverlay` 中读取此 tag 的值，传递给饰物 actor 的 `TAG_SCRIPT_DATA_NUM_3`（2889）。饰物 actor 在渲染时使用该值决定显示效果——推测用于控制饰物的第三层外观变体（如边框、特效、动画变体等）。

值的来源——此 tag 存储在英雄实体（HeroEntity）上，写入方未在客户端代码中。推测由服务端在对局中根据玩家选择的饰物及其外观配置写入。无 dbf 记录，无 CARD_TAG 记录——纯运行时 tag。

### 值的来源

服务端在对局中设置于英雄实体上。客户端仅读取，不写入此 tag。

### 生命周期

- **写入**：推测对局开始时由服务端根据玩家饰物选择写入
- **读取**：`SetupBGTrinket()`（排行榜初始化时）和 `UpdateTrinketTags()`（更新时）读取
- **变化**：客户端代码中无对此 tag 的 SetTag 调用（index 中的 SetTag 引用实际是对 `TAG_SCRIPT_DATA_NUM_3` 的写入，使用了此 tag 的值作为参数）。对局中是否会被服务端更新，客户端无法验证

## 代码引用

### PlayerLeaderboardPlayerOverlay.cs — `SetupBGTrinket()`（行：1076-1117）

```csharp
private bool SetupBGTrinket()
{
    if (this.m_trinketActor1 != null)
    {
        UnityEngine.Object.Destroy(this.m_trinketActor1.gameObject);
        this.m_trinketActor1 = null;
    }
    if (this.m_trinketActor2 != null)
    {
        UnityEngine.Object.Destroy(this.m_trinketActor2.gameObject);
        this.m_trinketActor2 = null;
    }
    if (this.m_trinketActorHeroPower != null)
    {
        UnityEngine.Object.Destroy(this.m_trinketActorHeroPower.gameObject);
        this.m_trinketActorHeroPower = null;
    }
    if (GameState.Get() == null)
    {
        return true;
    }
    if (this.HeroEntity == null)
    {
        Debug.LogWarning("SetupBGTrinket - Player Hero Entity is null");
        return false;
    }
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
    return this.InitTrinketActor(ref this.m_trinketActor1, tag, tag4, tag7, tag10, tag13) & this.InitTrinketActor(ref this.m_trinketActor2, tag2, tag5, tag8, tag11, tag14) & this.InitTrinketActor(ref this.m_trinketActorHeroPower, tag3, tag6, tag9, tag12, tag15);
}
```

行 1112：从英雄实体读取 tag 4219 的值（`tag11`），作为 `InitTrinketActor()` 的 `trinketSDN3` 参数传给第二件饰物 actor。所有 12 个 SDN/ALT_TEXT tag 在此方法中批量读取，按饰物槽位分组传入 `InitTrinketActor()`。

### PlayerLeaderboardPlayerOverlay.cs — `UpdateTrinketTags()`（行：1121-1144）

```csharp
public void UpdateTrinketTags()
{
    if (this.m_trinketActor1 != null)
    {
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1));
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2));
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3));
        this.m_trinketActor1.GetEntityDef().SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT));
    }
    if (this.m_trinketActor2 != null)
    {
        this.m_trinketActor2.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN1));
        this.m_trinketActor2.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN2));
        this.m_trinketActor2.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN3));
        this.m_trinketActor2.GetEntityDef().SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_SECOND_TRINKET_LEADERBOARD_ALT_TEXT));
    }
    if (this.m_trinketActorHeroPower != null)
    {
        this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN1));
        this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN2));
        this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN3));
        this.m_trinketActorHeroPower.GetEntityDef().SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, this.HeroEntity.GetTag(GAME_TAG.BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_ALT_TEXT));
    }
}
```

行 1134：从英雄实体重新读取 tag 4219，写入 `m_trinketActor2` 的 EntityDef 上的 `TAG_SCRIPT_DATA_NUM_3`。此方法在饰物需要刷新时调用（如对局中饰物状态变化后），将英雄实体上的最新值同步到饰物 actor。注意：此 `SetTag` 的写入目标是 `TAG_SCRIPT_DATA_NUM_3`（2889），而非 4219——该 tag 保持不变。

### PlayerLeaderboardPlayerOverlay.cs — `InitTrinketActor()`（行：1147-1193）

```csharp
private bool InitTrinketActor(ref Actor actor, int cardId, int trinketSDN1, int trinketSDN2, int trinketSDN3, int trinketAltText)
{
    if (cardId == 0)
    {
        return true;
    }
    bool result;
    using (DefLoader.DisposableFullDef fullDef = DefLoader.Get().GetFullDef(cardId))
    {
        if (fullDef == null || fullDef.EntityDef == null || fullDef.CardDef == null)
        {
            Log.Spells.PrintError("PlayerLeaderboardCard.InitTrinketActor(): Unable to load def for card ID {0}.", new object[]
            {
                cardId
            });
            result = false;
        }
        else
        {
            GameObject gameObject = AssetLoader.Get().InstantiatePrefab("Card_Hand_BG_Trinket.prefab:3c79ff39d8cdb154f86343c20ebf9c5a", AssetLoadingOptions.IgnorePrefabPosition);
            if (gameObject == null)
            {
                Log.Spells.PrintError("PlayerLeaderboardCard.InitTrinketActor(): Unable to load Hand Actor for entity def {0}.", new object[]
                {
                    fullDef.EntityDef
                });
                result = false;
            }
            else
            {
                actor = gameObject.GetComponentInChildren<Actor>();
                actor.Hide();
                if (actor != null)
                {
                    EntityDef entityDef = fullDef.EntityDef.Clone();
                    entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_1, trinketSDN1);
                    entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_2, trinketSDN2);
                    entityDef.SetTag(GAME_TAG.TAG_SCRIPT_DATA_NUM_3, trinketSDN3);
                    entityDef.SetTag(GAME_TAG.USE_ALTERNATE_CARD_TEXT, trinketAltText);
                    this.SetupActor(actor, null, null, fullDef, entityDef, 0, 0);
                }
                result = true;
            }
        }
    }
    return result;
}
```

`trinketSDN3` 参数（来自 tag 4219 的值）在第 1184 行写入克隆 EntityDef 的 `TAG_SCRIPT_DATA_NUM_3`。饰物 actor 后续渲染时使用这些 SCRIPT_DATA_NUM tag 决定外观显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN1 | 3806 | 同槽位——第二件饰物的 SDN1 参数 |
| BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN2 | 3813 | 同槽位——第二件饰物的 SDN2 参数 |
| BACON_HERO_SECOND_TRINKET_LEADERBOARD_ALT_TEXT | 3816 | 同槽位——第二件饰物的 ALT_TEXT 参数 |
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3 | 4218 | 同数据位——第一件饰物的 SDN3 参数 |
| BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN3 | 4220 | 同数据位——英雄技能饰物的 SDN3 参数 |
| TAG_SCRIPT_DATA_NUM_3 | 2889 | 写入目标——SDN3 值被 SetTag 到此 tag 供 actor 渲染 |
| BACON_SECOND_TRINKET_DATABASE_ID | 3742 | 上游——第二件饰物的 dbf ID，决定是否需要初始化饰物 actor |

## 值语义

**类型**：数值（外观参数 ID）

| 值 | 含义 |
|----|------|
| 0 | 推测：无 SDN3 数据（默认外观） |
| >0 | 推测：服务端指定的第三层脚本数据参数值，用于控制饰物渲染效果 |

## dbf

无 dbf 记录——纯运行时 tag。无 CARD_TAG 记录——无卡牌静态引用此 tag 值。
