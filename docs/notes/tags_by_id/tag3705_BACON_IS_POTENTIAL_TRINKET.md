# BACON_IS_POTENTIAL_TRINKET (3705)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 4 files, 5 call sites
> `_query_dbf_tag.py` → 5 records (CARD_TAG.json) | `_query_card_tag.py` → 5 cards
> 🔵 客户端可验证

## 机制

BACON_IS_POTENTIAL_TRINKET 是酒馆战棋（Battlegrounds）中标记一个实体是否为"潜在饰品"（potential trinket）的布尔型 tag。当此 tag 为真时，客户端会在多个层面改变实体的展示行为：

1. **大卡显示**：在 ActorNames 中，标记了此 tag 的酒馆饰品不会弹出大卡（big card），而是显示工具提示（tooltip）替代。
2. **大卡缩放**：在 BigCard 中，此 tag 影响大卡的缩放尺寸——手机端和桌面端有不同的缩放值。
3. **饰品控件动画**：在 BaconTrinketWidget 中，此 tag 控制饰品门的开启动画——标记时关闭门（`DoorClosed=true`），未标记时播放"Burst"特效。
4. **tag 变更响应**：在 Card 的 OnTagChanged 处理链中，此 tag 的变化会触发 BaconTrinketWidget 刷新饰品状态并通知排行榜更新。

值的写入方未在客户端代码中——推测由服务端在战棋对局中动态控制（如当玩家满足某条件后可发现饰品时设置）。

### 值的来源

推测由服务端 power 脚本在酒馆战棋对局中根据游戏状态动态写入。dbf 中有 5 条 CARD_TAG 记录：4 条值为 1、1 条值为 0（cardId 117801）。

### 生命周期

客户端仅读取（HasTag），不写入。推测对局中值可能动态变化——当玩家满足发现饰品条件时由服务端设置，发现完成后可能被清除。

## 代码引用

### ActorNames.cs — `ShouldDisplayTooltipInsteadOfBigCard()`（行 538-541）

```csharp
public static bool ShouldDisplayTooltipInsteadOfBigCard(Entity entity)
{
	return entity.GetCardType() == TAG_CARDTYPE.GAME_MODE_BUTTON || entity.IsBobQuest() || (entity.IsBattlegroundTrinket() && entity.HasTag(GAME_TAG.BACON_IS_POTENTIAL_TRINKET));
}
```

判断是否应该用工具提示替代大卡显示。对于酒馆饰品（`IsBattlegroundTrinket()`），当标记了此 tag 时不显示大卡。

### BigCard.cs — 大卡缩放任（行 535）

```csharp
else if (entity != null && entity.IsBattlegroundTrinket() && entity.HasTag(GAME_TAG.BACON_IS_POTENTIAL_TRINKET))
{
	if (UniversalInputManager.UsePhoneUI)
	{
		b = new Vector3(0f, 0f, 2f);
	}
	else
	{
		b = new Vector3(0f, 0f, 1f);
	}
}
```

在 BigCard 的缩放逻辑中，对于标记了此 tag 的酒馆饰品，根据平台（手机/桌面）设置不同的缩放偏移量。

### BaconTrinketWidget.cs — `UpdateTrinketState()` 中的门动画（行 74-86）

```csharp
if (isPotentialTrinketChanged)
{
	if (entity.HasTag(GAME_TAG.BACON_IS_POTENTIAL_TRINKET))
	{
		if (this.m_doorAnimator != null && !this.m_doorAnimator.GetBool("DoorClosed"))
		{
			this.m_doorAnimator.SetBool("DoorClosed", true);
		}
	}
	else if (this.m_VFXPlayerMaker != null)
	{
		this.m_VFXPlayerMaker.SendEvent("Burst");
	}
}
```

在 BaconTrinketWidget 的状态更新协程中，当 tag 存在时关闭饰品门动画，tag 不存在时播放"Burst"特效。

### Card.cs — OnTagChanged 处理链中的 tag 比较（行 3231, 3262）

```csharp
// 行 3229-3231: 进入 BACON_IS_POTENTIAL_TRINKET 所在的 tag 范围分支
else if (tag <= GAME_TAG.BACON_SHOW_OVERRIDEN_MINION_COST)
{
	if (tag <= GAME_TAG.BACON_IS_POTENTIAL_TRINKET)

// 行 3262-3281: BACON_IS_POTENTIAL_TRINKET 的变更处理
if (tag != GAME_TAG.BACON_IS_POTENTIAL_TRINKET)
{
	goto IL_A24;
}
if (!(this.m_actor != null))
{
	goto IL_A24;
}
BaconTrinketWidget component = this.m_actor.GetComponent<BaconTrinketWidget>();
if (!(component != null))
{
	goto IL_A24;
}
component.UpdateTrinketState(false, true, -1);
PlayerLeaderboardManager playerLeaderboardManager = PlayerLeaderboardManager.Get();
if (playerLeaderboardManager == null)
{
	goto IL_A24;
}
playerLeaderboardManager.NotifyBattlegroundsTrinketEnabledDirty();
```

在 Card 的 OnTagChanged 处理器中，BACON_IS_POTENTIAL_TRINKET 的变化会触发 BaconTrinketWidget 状态更新（`UpdateTrinketState(false, true, -1)`）并通知排行榜刷新饰品启用状态。同一 switch 链中相邻的 tag 包括 FORGE、BACON_COSTS_HEALTH_TO_BUY、FORGE_REVEALED、LAUNCHPAD。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TURNS_LEFT_TO_DISCOVER_TRINKET | 3738 | 同一 BaconTrinketWidget 更新逻辑中共同读取——前者控制门动画，后者控制倒计时显示 |
| BACON_COSTS_HEALTH_TO_BUY | 2911 | OnTagChanged 处理链中相邻，同在 BACON_SHOW_OVERRIDEN_MINION_COST 分支内 |
| FORGE_REVEALED | 3070 | OnTagChanged 处理链中相邻 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非潜在饰品——正常显示（但可能是已确定的饰品） |
| 1 | 潜在饰品——门关闭状态，不显示大卡，等待被确定 |

## dbf

CARD_TAG.json 中有 5 条记录：4 条值为 1（cardId: 126229, 126230, 116510, 116614），1 条值为 0（cardId: 117801）。其中 116510 和 116614 同时持有 BACON_TURNS_LEFT_TO_DISCOVER_TRINKET。无其他 dbf 来源。全部非 isReferenceTag、非 isPowerKeywordTag。
