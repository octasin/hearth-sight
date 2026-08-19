# BG_COMBAT_SPEED_MIN_COMBAT_EVENTS_REMAINING_TO_START (4035)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

控制酒馆战棋战斗加速的**启动门槛**——需要剩余的最小战斗事件（combat events）数，加速才会开始。在 `HandleCombatSpeedUp()` 协程中，经过 `BG_COMBAT_SPEED_START_TIME` 的等待期后，如果剩余战斗事件数小于此值，协程直接退出而不进入加速阶段。

这是战斗加速系统的保护机制：当战斗已接近尾声（剩余事件不足）时，跳过加速，避免在即将结束的战斗中出现不自然的加速行为。

值的来源：此 tag 在客户端代码中仅被读取，写入方未在客户端代码中。值应为服务端下发的游戏配置参数。

### 生命周期

对局开始时从服务端获取，`HandleCombatSpeedUp()` 协程启动后读取一次。对局过程中不会变化。

## 代码引用

### TB_BaconShop.cs — `HandleCombatSpeedUp()`（行：3066, 3084）

```csharp
private IEnumerator HandleCombatSpeedUp()
{
	int startTime = base.GetTag(GAME_TAG.BG_COMBAT_SPEED_START_TIME);
	float acceleration = (float)base.GetTag(GAME_TAG.BG_COMBAT_SPEED_ACCELERATION) / 1000f;
	float deceleration = (float)base.GetTag(GAME_TAG.BG_COMBAT_SPEED_DECELERATION) / 1000f;
	float maxSpeed = (float)base.GetTag(GAME_TAG.BG_COMBAT_SPEED_MAX_SPEED) / 1000f;
	int tag = base.GetTag(GAME_TAG.BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MIN);
	int tag2 = base.GetTag(GAME_TAG.BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MAX);
	int attacksRemainingBeforeSlowDown = UnityEngine.Random.Range(tag, tag2);
	int minEvenntsRemainingToStart = base.GetTag(GAME_TAG.BG_COMBAT_SPEED_MIN_COMBAT_EVENTS_REMAINING_TO_START);
	// ...等待 startTime...
	while (remainingCombatEvents == 0)
	{
		// ...等待有战斗事件...
	}
	if (remainingCombatEvents < minEvenntsRemainingToStart)
	{
		yield break;
	}
	// ...进入加速阶段...
```

如果剩余战斗事件数 `remainingCombatEvents` 小于此阈值，协程直接 `yield break` 退出——不加速。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BG_COMBAT_SPEED_START_TIME | 3909 | 同函数——加速前等待时间 |
| BG_COMBAT_SPEED_ACCELERATION | 3910 | 同函数——加速阶段的加速度 |
| BG_COMBAT_SPEED_DECELERATION | 3911 | 同函数——减速阶段的减速度 |
| BG_COMBAT_SPEED_MAX_SPEED | 3912 | 同函数——加速目标上限 |
| BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MIN | 3913 | 同函数——减速触发条件的随机下限 |
| BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MAX | 4072 | 同函数——减速触发条件的随机上限 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| N | 需要剩余的战斗事件数 ≥ N 才会启动加速；低于此值则跳过加速 |

值由服务端配置，客户端不做写入。
