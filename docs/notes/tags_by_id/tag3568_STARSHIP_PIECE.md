# STARSHIP_PIECE (3568)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 22 records (CARD_TAG.json) | `_query_card_tag.py` → 22 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

此 tag 标记一张卡牌为"星舰组件"（Starship Piece）。在炉石传说的星舰（Starship）机制中，星舰由多个组件卡牌组装而成。携带此 tag 的卡牌即为星舰的组成部分——它们可以被发射到战场上，也可以被查看和管理。

客户端通过此 tag 在以下场景中识别和操作星舰组件：

- **发射选择界面**：在 `ChoiceCardMgr` 构建星舰发射的子选项选择时，遍历候选卡片，通过此 tag 区分"发射选项本身"（卡牌 ID 为 `GDB_905`）和"星舰组件"（其余携带此 tag 的卡牌）。星舰组件被收集到 `m_starshipPiecesToView` 列表中用于后续展示
- **HUD 展示**：`StarshipHUDManager` 在初始化星舰组件展示时，通过此 tag 筛选子卡牌实体中的星舰组件，为它们创建 Actor（含卡牌美术和 premium 效果）并添加到展示列表

### 值的来源

dbf 静态配置（`CARD_TAG` 表，22 条记录，全部值为 1）。写入方为数据配置。

### 生命周期

对局中不变。此 tag 在卡牌实体创建时从 dbf 加载，整个对局期间只读（仅用于分类和 UI 展示判断）。

## 代码引用

### ChoiceCardMgr.cs — 星舰发射子选项构建（行：2156）
```csharp
Entity launchChoiceEntity = null;
this.m_starshipPiecesToView.Clear();
for (int i = 0; i < choiceState.m_cards.Count; i++)
{
	Card card = choiceState.m_cards[i];
	Entity entity = card.GetEntity();
	if (card.GetEntity().GetCardId() == "GDB_905")
	{
		launchChoiceEntity = entity;
	}
	else if (entity.HasTag(GAME_TAG.STARSHIP_PIECE))
	{
		this.m_starshipPiecesToView.Add(entity.GetEntityId());
	}
}
```

星舰发射选择构建（行 2156）：遍历候选卡片。`GDB_905` 是发射选项实体本身（不归类为组件），其余携带 `STARSHIP_PIECE` tag 的实体被识别为星舰组件，添加到 `m_starshipPiecesToView` 列表中。后续该列表用于在 HUD 中展示各组件详情。

### StarshipHUDManager.cs — 星舰组件 Actor 创建（行：217）
```csharp
for (int i = 0; i < subcardEntityIds.Count; i++)
{
	Entity entity = gameState.GetEntity(subcardEntityIds[i]);
	Card card = entity.GetCard();
	if (entity != null && entity.HasTag(GAME_TAG.STARSHIP_PIECE) && !card.GetActor())
	{
		TAG_PREMIUM tag = (TAG_PREMIUM)entity.GetTag(GAME_TAG.PREMIUM);
		card.UpdateActor(true, ActorNames.GetHandActorByTags(entity, tag));
		card.GetActor().Hide();
	}
}
```

`OnStarshipPiecesChanged` 方法（行 217）：收到星舰组件变更通知后，遍历子卡牌实体列表。对携带此 tag 且尚未创建 Actor 的实体，初始化其手牌 Actor（含 premium 类型），然后隐藏——Actor 创建后由后续的 `InitializeAndShowStarshipPieces` 统一控制显示。

### StarshipHUDManager.cs — 星舰组件展示列表收集（行：239）
```csharp
for (int i = 0; i < subcardEntityIds.Count; i++)
{
	Entity entity = gameState.GetEntity(subcardEntityIds[i]);
	if (entity != null && entity.HasTag(GAME_TAG.STARSHIP_PIECE))
	{
		Actor actor = entity.GetCard().GetActor();
		this.m_starshipPiecesToShow.Add(actor);
		actor.Hide();
	}
}
this.ShowCards(0);
```

`InitializeAndShowStarshipPieces` 方法（行 239）：再次遍历实体列表，收集携带此 tag 的组件的 Actor，添加到 `m_starshipPiecesToShow` 列表，然后调用 `ShowCards(0)` 开始卡片序列展示动画。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| STARSHIP | 3555 | 星舰本体标记——STARSHIP_PIECE 标记组件卡牌，STARSHIP 标记星舰本体，两者配合构成星舰机制的分类体系 |
| PREMIUM | 12 | 同一代码块中读取以获取组件卡牌的 premium 品质（普通/金色/异画）来决定 Actor 资源 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1（HasTag 为 true） | 此卡牌为星舰组件——可被发射、查看、组装到星舰中 |
| 0 或未设置（HasTag 为 false） | 非星舰组件 |

dbf 中 22 条记录全部为值 1。
