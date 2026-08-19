# BACON_TURNS_LEFT_TO_DISCOVER_TRINKET (3738)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG.json) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证

## 机制

BACON_TURNS_LEFT_TO_DISCOVER_TRINKET 是酒馆战棋中记录剩余可发现饰品回合数的数值型 tag。其值表示距离下次可发现饰品还剩多少回合。

客户端在两个位置读取此值：

1. **BaconTrinketWidget 协程**：当 tag 值变化时，小部件读取最新值。值为 -1 时不更新（保留上次缓存值）；值为 1 时触发"LightningShake"视觉特效，提醒玩家即将可以/需要发现饰品。
2. **Card OnTagChanged 处理链**：tag 变化时通知 BaconTrinketWidget 刷新倒计时状态（`UpdateTrinketState(true, false, change.newValue)`）。

值的写入方未在客户端代码中——推测由服务端在每回合开始时递减（类似倒计时机制）。

### 值的来源

推测由服务端 power 脚本维护——当玩家满足饰品发现条件后，服务端设置初始值，每回合递减。dbf 中仅 2 张卡牌有初始配置（cardId 116510 值为 5，cardId 116614 值为 8）。

### 生命周期

客户端仅读取，不写入。推测值在对局中动态变化——每回合递减直至为 0 或 1 时触发发现。

## 代码引用

### BaconTrinketWidget.cs — 更新协程中读取（行 63-73）

```csharp
if (turnLeftChanged)
{
	if (turnsLeftToDiscover == -1)
	{
		turnsLeftToDiscover = entity.GetTag(GAME_TAG.BACON_TURNS_LEFT_TO_DISCOVER_TRINKET);
	}
	if (turnsLeftToDiscover == 1 && this.m_VFXPlayerMaker != null)
	{
		this.m_VFXPlayerMaker.SendEvent("LightningShake");
	}
}
```

在 BaconTrinketWidget 的状态更新协程中，当回合数变化且当前缓存值为 -1 时读取实体最新值。剩余 1 回合时触发"LightningShake"特效提醒玩家。此代码块紧邻 BACON_IS_POTENTIAL_TRINKET 的检查（同一协程内）。

### Card.cs — OnTagChanged 处理链（行 3309-3329）

```csharp
else if (tag <= GAME_TAG.END_OF_TURN_TRIGGER)
{
	if (tag != GAME_TAG.BACON_TURNS_LEFT_TO_DISCOVER_TRINKET)
	{
		if (tag != GAME_TAG.END_OF_TURN_TRIGGER)
		{
			goto IL_A24;
		}
		goto IL_817;
	}
	else
	{
		if (!(this.m_actor != null))
		{
			goto IL_A24;
		}
		BaconTrinketWidget component2 = this.m_actor.GetComponent<BaconTrinketWidget>();
		if (component2 != null)
		{
			component2.UpdateTrinketState(true, false, change.newValue);
			goto IL_A24;
		}
```

在 Card 的 OnTagChanged 处理链中，BACON_TURNS_LEFT_TO_DISCOVER_TRINKET 的变化会触发 BaconTrinketWidget 更新倒计时状态（参数：`turnLeftChanged=true, isPotentialTrinketChanged=false, turnsLeftToDiscover=change.newValue`）。同一分支内相邻 tag 包括 END_OF_TURN_TRIGGER。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_IS_POTENTIAL_TRINKET | 3705 | 同一 BaconTrinketWidget 协程内相邻检查——前者控制门动画，后者控制倒计时。二者协作管理饰品发现流程的 UI 展示 |
| END_OF_TURN_TRIGGER | 3744 | OnTagChanged 处理链中相邻，同在 END_OF_TURN_TRIGGER 分支内 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| -1 | 未初始化/不适用——BaconTrinketWidget 保留缓存值 |
| 0 | 已无剩余回合——到达发现节点 |
| 1 | 最后 1 回合——触发"LightningShake"视觉提醒 |
| 5 | dbf 初始值（cardId 116510） |
| 8 | dbf 初始值（cardId 116614） |

对局中值由服务端递减，客户端仅读取。

## dbf

CARD_TAG.json 中有 2 条记录：cardId 116510（值 5）、cardId 116614（值 8）。这两张卡牌同时持有 BACON_IS_POTENTIAL_TRINKET=1。无其他 dbf 来源。全部非 isReferenceTag、非 isPowerKeywordTag。
