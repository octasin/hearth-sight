# BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN1 (3806)

> **Tier 1** | 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> `_classify.py` → depth: deep

## 机制

BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN1 是酒馆战棋排行榜中第二饰品文本标识的 tag（SDN 推测为某种文本标识缩写）。客户端代码中此 tag 的值作为一个整数被读取和转发，最终写入饰品 actor EntityDef 的 `TAG_SCRIPT_DATA_NUM_1`。值的最终消费（如文本查找）未在客户端代码中展示——客户端仅负责将 SDN 值传递到推测供卡片渲染系统读取的 tag 上。

tag 的消费端按两条维度组织：

- **按 SDN 槽位编号**：三种饰品类型（第一/第二/英雄技能）各有一组 SDN tag。HandleTagChange 中的范围检查 `tag - SDN1 > 2` 覆盖 3805-3807，即**三种饰品各自的 SDN1 槽位**（3805=第一饰品, 3806=第二饰品, 3807=英雄技能饰品）。同理，SDN2 槽位为 3812/3813/3814，SDN3 槽位为 4218/4219/4220。
- **按饰品实例**：第二饰品的完整文本由四个 tag 驱动——SDN1（3806）、SDN2（3813）、SDN3（4219）、ALT_TEXT（3816）。在 SetupBGTrinket 和 UpdateTrinketTags 中，这四个值分别写入 TAG_SCRIPT_DATA_NUM_1/2/3 和 USE_ALTERNATE_CARD_TEXT，三个槽位推测对应卡片文本模板中不同的占位符位置。

值的写入方未在客户端代码中——HeroEntity 上的原始值由服务端写入。客户端仅有读取和转发逻辑。

### 值的来源

推测由服务端在饰品被选择/更新时写入英雄实体（HeroEntity），值为一个整数。dbf 中无记录。

### 生命周期

1. **服务端写入**：HeroEntity 上的原始 SDN 值由服务端设置（客户端代码中无 SetTag 到 HeroEntity 的路径）
2. **客户端初始化**：`PlayerLeaderboardPlayerOverlay.SetupBGTrinket()` 从 HeroEntity 读取本 tag 的值，传入 `InitTrinketActor()`，后者将其通过 SetTag 写入克隆 EntityDef 的 `TAG_SCRIPT_DATA_NUM_1`（ID=2）
3. **运行时刷新**：对局中 HeroEntity 上的值可能随饰品选择/替换而变化，`UpdateTrinketTags()` 将最新 SDN 值同步到已创建的饰品 actor EntityDef
4. **tag 变更监听**：`Entity.HandleTagChange()` 中以 tag 3805 作为范围边界——tag 值在 SDN1..SDN1+2（3805-3807）范围内的变更不会触发提前返回，而是进入后续 tag 处理链路

对局中此值可能变化：饰品选择阶段服务端写入 SDN，客户端初始化时读取并转发到饰品 actor，饰品/文本刷新时重新同步。

## 代码引用

### 子系统一：排行榜面板初始化 — PlayerLeaderboardPlayerOverlay.cs

#### `SetupBGTrinket()` 读取 SDN1（行 1076-1117）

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
	return this.InitTrinketActor(ref this.m_trinketActor1, tag, tag4, tag7, tag10, tag13)
	     & this.InitTrinketActor(ref this.m_trinketActor2, tag2, tag5, tag8, tag11, tag14)
	     & this.InitTrinketActor(ref this.m_trinketActorHeroPower, tag3, tag6, tag9, tag12, tag15);
}
```

从 HeroEntity 读取第二饰品的 SDN1 值（tag5，即本 tag 3806），作为 `InitTrinketActor` 的第二个参数传入，初始化 m_trinketActor2。所有 15 个 tag 按 5 个一组对应三种饰品类型（第一/第二/英雄技能），每组包含 dbf ID + SDN1 + SDN2 + SDN3 + ALT_TEXT。`tag4`（3805）和 `tag5`（3806）分别是第一饰品和第二饰品的 SDN1——属于同一"SDN 槽位 1"组但服务于不同饰品实例。

#### `InitTrinketActor()` 写入 EntityDef（行 1147-1193）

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

将 SDN1 值写入克隆 EntityDef 的 `TAG_SCRIPT_DATA_NUM_1`（ID=2）。SDN2 写入 `TAG_SCRIPT_DATA_NUM_2`（ID=3），SDN3 写入 `TAG_SCRIPT_DATA_NUM_3`（ID=2889）。这些 tag 推测对应卡片文本模板中的占位符（`$1`/`$2`/`$3`），供文本渲染系统读取——TAG_SCRIPT_DATA_NUM_1 的消费端代码未在本文档中展示。

### 子系统二：运行时刷新 — PlayerLeaderboardPlayerOverlay.cs

#### `UpdateTrinketTags()` 同步 SDN 值（行 1121-1144）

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

运行时将 HeroEntity 上的最新 SDN 值同步到已创建的饰品 actor EntityDef。本 tag（3806）的 GetTag 值通过 SetTag 写入 `TAG_SCRIPT_DATA_NUM_1`。三种饰品类型（第一/第二/英雄技能）各自按相同模式同步 4 个 tag（SDN1-SDN3 + ALT_TEXT）。

### 子系统三：tag 变更分派 — Entity.cs

#### `HandleTagChange()` 范围边界检查（行 1109-1128）

```csharp
else if (tag - GAME_TAG.TITAN_ABILITY_USED_1 > 2)
{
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
		if (playerLeaderboardManager3 == null)
		{
			return;
		}
		playerLeaderboardManager3.NotifyPlayerTileEvent(base.GetTag(GAME_TAG.PLAYER_ID), PlayerLeaderboardManager.PlayerTileEvent.TRINKET_UPDATE, true);
		return;
	}
}
else
{
	Card card3 = this.GetCard();
	if (!(card3 != null))
	{
		return;
	}
	Actor actor6 = card3.GetActor();
	if (actor6 != null)
	{
		actor6.UpdateTitanPips((GAME_TAG)change.tag, change.newValue);
		return;
	}
	return;
}
```

`HandleTagChange()` 为 Entity tag 变更的集中分派方法。tag 3805 在此作为范围边界——当变化的 tag 在 SDN1..SDN1+2（3805-3807）范围内时，`tag - SDN1 > 2` 为 false，不会触发 `return`，意味着该 tag 变更不会被此分支提前返回拦截，而是进入后续处理链路。

注意：3805-3807 覆盖的是三种饰品各自的 SDN1（第一=3805, 第二=3806, 英雄技能=3807），而非第一饰品的 SDN1-SDN3（后者分别在 3805/3812/4218，不在同一连续范围）。另外，此处的 `NotifyPlayerTileEvent(TRINKET_UPDATE)` 由 `BACON_FIRST_TRINKET_DATABASE_ID`（3741-3743）范围的 tag 变更触发，与 SDN 范围是并列的相邻分支——SDN tag 变更不直接触发 TRINKET_UPDATE 事件。

### 子系统四：枚举定义 — GAME_TAG.cs

#### 枚举定义（行 1795-1817）

```csharp
BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1 = 3805,
BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN1,
BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN1,
BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN2 = 3812,
BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN2,
BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN2,
BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN3 = 4218,
BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN3,
BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN3,
BACON_HERO_FIRST_TRINKET_LEADERBOARD_ALT_TEXT = 3815,
BACON_HERO_SECOND_TRINKET_LEADERBOARD_ALT_TEXT,
BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_ALT_TEXT,
```

SDN1-3 的 ID 不连续（3805-3807, 3812-3814, 4218-4220）。`HandleTagChange()` 中的 `tag - SDN1 > 2` 范围检查覆盖 3805-3807，仅覆盖三种饰品各自的 SDN1 槽位。SDN2（3812+）在更下游另有独立的范围检查（`tag - SDN2 > 5`，行 1147）。

## 关联 tag

> 以下 tag ID 均从 `GAME_TAG.cs` 枚举定义直接读取验证，非推算。

### SDN1 槽位（三种饰品各自的第一文本槽位，HandleTagChange 中连续范围检查 3805-3807）

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1 | 3805 | 同槽位——第一饰品的 SDN1 |
| BACON_HERO_HEROPOWER_TRINKET_LEADERBOARD_SDN1 | 3807 | 同槽位——英雄技能饰品的 SDN1 |

### 第二饰品完整文本集（SetupBGTrinket / InitTrinketActor 中同一调用）

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN2 | 3813 | 第二饰品的第二个槽位，写入 TAG_SCRIPT_DATA_NUM_2 |
| BACON_HERO_SECOND_TRINKET_LEADERBOARD_SDN3 | 4219 | 第二饰品的第三个槽位，写入 TAG_SCRIPT_DATA_NUM_3 |
| BACON_HERO_SECOND_TRINKET_LEADERBOARD_ALT_TEXT | 3816 | 第二饰品的替代文本开关，写入 USE_ALTERNATE_CARD_TEXT |

### 上游 tag（定义饰品身份）

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_SECOND_TRINKET_DATABASE_ID | 3742 | 同一 `InitTrinketActor` 调用——dbf ID 决定加载哪个饰品预制体，SDN 决定文本 |

### 下游写入目标

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TAG_SCRIPT_DATA_NUM_1 | 2 | SDN1 值通过 SetTag 写入此 tag |
| TAG_SCRIPT_DATA_NUM_2 | 3 | SDN2 值写入此 tag |
| TAG_SCRIPT_DATA_NUM_3 | 2889 | SDN3 值写入此 tag |
| USE_ALTERNATE_CARD_TEXT | 955 | ALT_TEXT 值写入此 tag，推测控制替代文本渲染 |

### HandleTagChange 中的同级范围边界

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_FIRST_TRINKET_DATABASE_ID | 3741 | 同一 HandleTagChange 块中的相邻分支——DB_ID 范围直接触发 TRINKET_UPDATE 事件 |

## 值语义

**类型**：数值（整数）

客户端代码仅展示此值被读取（GetTag）和转发（SetTag 到 TAG_SCRIPT_DATA_NUM_1）。具体数值的含义——包括 0 是否表示"无文本"、非零值如何映射到具体文本——未在客户端代码中展示。值的写入方（HeroEntity 上的原始值）推测由服务端控制。

dbf 中无记录（`_query_dbf_tag.py` → total_records: 0，`_query_card_tag.py` → 0 cards）。

## dbf

无任何 dbf 记录（`_query_dbf_tag.py` → total_records: 0，`_query_card_tag.py` → 0 cards）。此 tag 完全由服务端运行时控制，不依赖 dbf 静态配置。
