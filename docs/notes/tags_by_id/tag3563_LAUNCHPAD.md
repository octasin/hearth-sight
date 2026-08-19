# LAUNCHPAD (3563)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 6 files, 7 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag + HasTag 存在）

## 机制

此 tag 标记一张星舰（Starship）卡牌具有"发射台"能力。在炉石传说的星舰机制中，星舰是一类可在对局中组装和发射的特殊随从。发射台（Launchpad）是星舰的一个子类型，表示该星舰可以发射子随从/能力（类似 Titan 的多个技能选择）。

客户端的多个子系统读取此 tag 来区分普通星舰和发射台星舰：

- **实体分类**：`EntityBase.IsLaunchpad()` 通过此 tag 判断实体是否为发射台星舰（与 `IsTitan()` 和 `IsStarship()` 并列的分类方法）
- **视觉特效**：`Actor.UpdateLaunchpadComponents()` 在星舰为发射台时显示专用法术特效（`STARSHIP_LAUNCHPAD_NORMAL/GOLDEN/SIGNATURE`）
- **子选项选择**：`ChoiceCardMgr` 在创建子选项选择 UI 时，如果实体有发射台 tag，标记为 `isLaunchpadAbility`，影响选择界面的布局
- **回合结束按钮**：`EndTurnButton` 在判断回合是否可以结束时，检查发射台实体的子选项状态——如果子选项中存在非 `GDB_906` 的选项且有 PlayError，则不允许结束回合（防止玩家在未选择发射台能力的情况下误结束回合）
- **输入处理**：`InputManager` 处理星舰点击时，发射台星舰有特殊的拖拽和对手查看逻辑

值的写入方未在客户端代码中。推测由服务端在星舰卡牌数据中设置，根据卡牌的 dbf 定义决定该星舰是否具备发射台能力。

### 值的来源

dbf 无记录（`_query_dbf_tag.py` 返回 0），但指数中记录了客户端 HasTag/GetTag 消费。推测此 tag 的值由服务端在实体创建时根据卡牌内部数据设置，或通过 power 脚本赋予。

### 生命周期

对局中不变——星舰在创建时确定是否为发射台，整个对局期间此标记不变。

## 代码引用

### 读取侧 — 实体分类

#### EntityBase.cs — `IsLaunchpad()`（行：418）
```csharp
public bool IsLaunchpad()
{
	return this.GetTag(GAME_TAG.LAUNCHPAD) != 0;
}
```

实体级分类方法（行 418），与 `IsStarship()` 并列。发射台是星舰的子类型——所有发射台都是星舰，但并非所有星舰都是发射台。

### 响应侧 — UI 和视觉系统

#### Actor.cs — `UpdateLaunchpadComponents()`（行：4894）
```csharp
public void UpdateLaunchpadComponents()
{
	if (this.m_entity == null)
	{
		return;
	}
	Spell spell = null;
	if (this.m_entity.IsStarship() && this.m_entity.HasTag(GAME_TAG.LAUNCHPAD))
	{
		for (int i = 0; i < this.m_ownedSpells.Count; i++)
		{
			if (this.m_ownedSpells.ContainsKey(SpellType.STARSHIP_LAUNCHPAD_NORMAL))
			{
				spell = this.m_ownedSpells[SpellType.STARSHIP_LAUNCHPAD_NORMAL];
				break;
			}
			if (this.m_ownedSpells.ContainsKey(SpellType.STARSHIP_LAUNCHPAD_GOLDEN))
			{
				spell = this.m_ownedSpells[SpellType.STARSHIP_LAUNCHPAD_GOLDEN];
				break;
			}
```

双重条件（行 4894）：`IsStarship() && HasTag(LAUNCHPAD)`。只有同时满足"是星舰"和"有发射台 tag"才显示发射台专用视觉法术。

#### Card.cs — OnTagChange 处理（行：3260）
```csharp
if (tag != GAME_TAG.LAUNCHPAD)
{
	if (tag != GAME_TAG.BACON_IS_POTENTIAL_TRINKET)
	{
		goto IL_A24;
	}
}
```

Card 的 tag 变更处理中的分支（行 3260）。当 `LAUNCHPAD` tag 变化时，执行后续的 actor 组件更新逻辑。

### 交互侧 — 用户操作处理

#### ChoiceCardMgr.cs — SubOptionChoice 构建（行：2413）
```csharp
choiceState.m_isTitanAbility = entity.IsTitan();
choiceState.m_isMagicItemDiscover = entity.HasTag(GAME_TAG.BACON_IS_MAGIC_ITEM_DISCOVER);
choiceState.m_isLaunchpadAbility = entity.HasTag(GAME_TAG.LAUNCHPAD);
```

子选项选择状态初始化（行 2413）。发射台能力的选择与 Titan 能力选择共享同一子选项系统，通过 `m_isLaunchpadAbility` 标记区分。

#### EndTurnButton.cs — 回合结束判定（行：176）
```csharp
if (entity.HasTag(GAME_TAG.LAUNCHPAD) && flag)
{
	using (List<Network.Options.Option.SubOption>.Enumerator enumerator2 = option.Subs.GetEnumerator())
	{
		while (enumerator2.MoveNext())
		{
			Network.Options.Option.SubOption subOption = enumerator2.Current;
			if (!(gameState.GetEntity(subOption.ID).GetCardId() == "GDB_906") && subOption.PlayErrorInfo.IsValid())
			{
				return false;
			}
		}
		continue;
	}
}
```

回合结束按钮的保护逻辑（行 176）：如果发射台星舰有未解决的子选项（且不是特定的 `GDB_906` 卡牌），则阻止结束回合，确保玩家不会在未选择发射台能力时误操作。

#### InputManager.cs — 拖拽保护 + 对手查看（行：3352, 3356）
```csharp
if (clickedEntity.IsStarship() && clickedEntity.HasTag(GAME_TAG.LAUNCHPAD) && !mouseButtonUp && this.m_dragging)
{
	return;
}
if (clickedEntity.IsStarship() && clickedEntity.IsControlledByOpposingSidePlayer() && clickedEntity.HasTag(GAME_TAG.LAUNCHPAD))
{
	ChoiceCardMgr choiceCardMgr = ChoiceCardMgr.Get();
	if (choiceCardMgr != null && !this.m_isShowingStarshipUI)
	{
		choiceCardMgr.ShowStarshipPiecesForOpposingPlayer(clickedEntity);
		this.m_isShowingStarshipUI = true;
		this.SetShouldHideTooltip();
	}
	return;
}
```

行 3352：拖拽保护——如果正在拖拽发射台星舰，阻止后续的点击逻辑。

行 3356：对手星舰查看——点击对手的发射台星舰时，展示该星舰的组件列表（类似 Titan 查看对手技能），同时隐藏普通 tooltip。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| STARSHIP | 3555 | 星舰标记——LAUNCHPAD 的实体同时必须有此 tag，`Actor.UpdateLaunchpadComponents` 中双重条件判断 |
| TAG_LAUNCHPAD_ABILITY | 3628 | 发射台能力标记——`EntityBase.cs` 中 `IsStarshipLaunchAbility()` 使用此 tag，与 LAUNCHPAD 配合区分"星舰本体有发射台"和"具体能力" |
| TITAN | 2972 | 同为多子选项随从类型——`ChoiceCardMgr` 中 `m_isTitanAbility` 和 `m_isLaunchpadAbility` 并列设置 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1（非零） | 该星舰具有发射台能力（可发射子随从/能力） |
| 0 或未设置 | 普通星舰，无发射台能力 |
