# BACON_COMPANION_ID (2130)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 5 call sites
> `_query_dbf_tag.py` → 126 records (CARD_TAG) | `_query_card_tag.py` → 126 cards
> 🔵 客户端可验证

## 机制

BACON_COMPANION_ID 是一个数据库引用 tag，存储 Battlegrounds 伙伴（Buddy）实体的数据库 ID。它将英雄卡与其伙伴卡关联起来——英雄卡上记录其伙伴 ID，客户端通过此 tag 获取伙伴的 EntityDef 来渲染伙伴卡牌的大图（BigCard）和战场显示。

消费方式：
1. 读取英雄的 BACON_COMPANION_ID → 加载对应伙伴的 EntityDef → 显示伙伴大图
2. TeammateViewer 中使用此 ID 设置 HeroBuddyWidget
3. 实体自身也存储此 tag，`GetHeroBuddyId()` 优先从英雄处获取，回退到自身

此 tag 的值来自 dbf 静态数据——每张伙伴卡有一个唯一的数据库 ID。

## 代码引用

### BigCard.cs — `GetBuddyCardId()` (行: 1911)

```csharp
private int GetBuddyCardId(Entity entity, Card card)
{
	int num = entity.GetTag(GAME_TAG.BACON_COMPANION_ID);
	Player player = entity.IsControlledByOpposingSidePlayer() ? GameState.Get().GetOpposingSidePlayer() : GameState.Get().GetFriendlySidePlayer();
	Entity entity2 = (player != null) ? player.GetHero() : null;
	int num2 = (entity2 == null) ? 0 : entity2.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
	if (card.GetZone() is ZoneTeammatePlay)
	{
		num2 = entity.GetTag(GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED);
	}
```

读取英雄实体的 BACON_COMPANION_ID 作为伙伴卡 ID，用于后续加载伙伴 EntityDef。

### BigCard.cs — `SetupActor()` (行: 2064)

```csharp
				int tag2 = entityDef3.GetTag(GAME_TAG.BACON_COMPANION_ID);
				EntityDef entityDef4 = DefLoader.Get().GetEntityDef(tag2, true);
				if (entityDef4 == null)
				{
					Log.Gameplay.PrintError("BigCard.SetupActor(): Unable to load EntityDef for card ID {0}.", new object[]
					{
						tag2
					});
				}
```

从 EntityDef 读取 BACON_COMPANION_ID，用该值加载对应的伙伴 EntityDef 来显示大图。

### Entity.cs — `GetHeroBuddyId()` (行: 2038-2041)

```csharp
			return fullDef.EntityDef.GetTag(GAME_TAG.BACON_COMPANION_ID);
		}
	}
	return base.GetTag(GAME_TAG.BACON_COMPANION_ID);
}
```

`GetHeroBuddyId()` 的第一条路径——优先从英雄卡的 EntityDef 中读取 BACON_COMPANION_ID 获取伙伴 ID。第二条路径（行 2041）——回退到自身 tag。

### TeammateViewer.cs — 伙伴 widget 设置 (行: 226)

```csharp
		entityActor.gameObject.GetComponent<HeroBuddyWidgetCoinBased>().SetHeroBuddyIDOverride(entity.GetTag(GAME_TAG.BACON_COMPANION_ID));
```

TeammateViewer 中读取 tag 值传给 HeroBuddyWidget 的 ID 覆写方法，用于渲染组队观战模式下的伙伴显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_BUDDY | 2154 | 伙伴卡的标记 tag——BACON_COMPANION_ID 指向的实体通常带有 BACON_BUDDY 标记 |
| BACON_PLAYER_NUM_HERO_BUDDIES_GAINED | 2841 | 与 BACON_COMPANION_ID 在同一代码块中读取——控制伙伴数量相关的显示逻辑 |

## 值语义

**类型**：数值（int）——实体数据库 ID 引用

| 值 | 含义 |
|----|------|
| 0 或未设置 | 无关联伙伴 |
| 正整数 | 伙伴卡实体的数据库 ID（如 77502、77872 等），用于 `DefLoader.Get().GetEntityDef()` 加载 |

126 张卡牌在 CARD_TAG 中设置了此 tag，值分布为各不重复的伙伴实体 ID。

## dbf

126 条 CARD_TAG 记录（全部唯一 cardId — 每张伙伴卡各一条）。无 KEYWORD_TEXT 或 SUBSET_RULE 记录。tag 值在 dbf 中为静态配置，运行时由客户端读取。
