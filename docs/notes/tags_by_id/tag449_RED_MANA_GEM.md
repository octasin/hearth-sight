# RED_MANA_CRYSTALS (449)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites | 🔵 客户端可验证
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

RED_MANA_CRYSTALS 标记一个实体使用"红色法力水晶"——一种特殊的法力消耗方式，消耗时不触发常规的"花费法力"通知和水晶消耗动画。在客户端中此 tag 有两个消费点：

1. **InputManager 法力预测**：玩家打出卡牌时，客户端预测法力消耗。如果实体有 RED_MANA_CRYSTALS，则跳过 `NotifyOfSpentMana()` 和 `UpdateSpentMana()` 调用——红色法力不经过常规的法力消耗动画路径。

2. **Player OnFriendlyPlayerTagChanged**：当友方玩家的 tag 变化时，如果检测到 RED_MANA_CRYSTALS 的值变化，调用 `ManaCrystalMgr.Get().TurnCrystalsRed()` 将法力水晶 UI 变为红色——纯粹的视觉状态切换。

dbf 中无记录（0 条 CARD_TAG），说明此 tag 是纯运行时 tag，值由服务端在游戏过程中动态设置。

### 值的来源

纯运行时 tag，无 dbf 静态配置。值由服务端在对局中动态写入，客户端仅消费。

### 生命周期

对局中由服务端动态设置。客户端通过 OnFriendlyPlayerTagChanged 回调感知值变化并驱动红色水晶 UI。值在游戏中可变——oldValue/newValue 参数说明此 tag 追踪当前红色法力水晶的数量。

## 代码引用

### InputManager.cs — 法力消耗预测（行：5509）

```csharp
	int realTimeCost = entity.GetRealTimeCost();
	int realTimeTempMana = friendlySidePlayer.GetRealTimeTempMana();
	if (realTimeTempMana > 0)
	{
		int num = Mathf.Clamp(realTimeCost, 0, realTimeTempMana);
		friendlySidePlayer.NotifyOfUsedTempMana(num);
		ManaCrystalMgr.Get().DestroyTempManaCrystals(num);
	}
	int num2 = realTimeCost - realTimeTempMana;
	if (num2 > 0 && !entity.HasTag(GAME_TAG.RED_MANA_CRYSTALS))
	{
		friendlySidePlayer.NotifyOfSpentMana(num2);
		ManaCrystalMgr.Get().UpdateSpentMana(num2);
	}
	friendlySidePlayer.UpdateManaCounter();
	this.m_entitiesThatPredictedMana.Add(entity);
```

使用 RED_MANA_CRYSTALS 的实体跳过常规的法力消耗通知——`NotifyOfSpentMana` 和 `UpdateSpentMana` 不被调用。临时法力（temp mana）的处理不受此 tag 影响，仅影响常规法力消耗路径。

### Player.cs — `OnFriendlyPlayerTagChanged()` — 红色水晶视觉（行：1659）

```csharp
	else if (tag != GAME_TAG.JADE_GOLEM)
	{
		if (tag != GAME_TAG.RED_MANA_CRYSTALS)
		{
			return;
		}
		ManaCrystalMgr.Get().TurnCrystalsRed(change.oldValue, change.newValue);
		return;
	}
```

OnFriendlyPlayerTagChanged 方法中，当检测到 RED_MANA_CRYSTALS tag 变更时，调用 `ManaCrystalMgr.TurnCrystalsRed()` 切换法力水晶 UI 的红色显示状态。`change.oldValue` 和 `change.newValue` 控制红色水晶的数量。

### Player.cs — `OnFriendlyPlayerTagChanged()` — 比较跳转（行：1481）

```csharp
private void OnFriendlyPlayerTagChanged(TagDelta change)
{
	GAME_TAG tag = (GAME_TAG)change.tag;
	if (tag <= GAME_TAG.RED_MANA_CRYSTALS)
	{
		if (tag <= GAME_TAG.OVERLOAD_OWED)
		{
			if (tag <= GAME_TAG.NUM_TURNS_LEFT)
			{
				if (tag == GAME_TAG.RESOURCES_USED)
				{
```

此处的 `tag <= GAME_TAG.RED_MANA_CRYSTALS` 是数值比较跳转而非语义关联——用于在 tag 变更分发函数中按 ID 排序定位目标分支。不是对 RED_MANA_CRYSTALS 的语义消费。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERLOAD_OWED | 296 | OnFriendlyPlayerTagChanged 中同属 mana 相关 tag 的分支相邻——红色水晶和过载同属法力系统的特殊情况 |
| RESOURCES_USED | 25 | OnFriendlyPlayerTagChanged 中同一分支链——常规法力消耗和红色法力通过不同路径处理 |
| JADE_GOLEM | 441 | OnFriendlyPlayerTagChanged 中相邻的比较分支，与 RED_MANA_CRYSTALS 同属 else-if 分支链 |

## 值语义

**类型**：数值（从代码推断——TurnCrystalsRed 的 oldValue/newValue 参数暗示此 tag 存储红色法力水晶的数量）

| 值 | 含义 |
|----|------|
| 0 | 无红色法力水晶（默认） |
| N (N > 0) | 当前有 N 个红色法力水晶可用 |

写入方未在客户端代码中。值由服务端设置，客户端仅消费——读取数量以驱动法力水晶 UI 的红色显示，以及在打出红色法力卡牌时跳过常规法力消耗动画。

## dbf 数据

dbf 无记录——纯运行时 tag，值为服务端在对局中动态设置。
