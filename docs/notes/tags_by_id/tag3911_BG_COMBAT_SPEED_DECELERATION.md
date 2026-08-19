# BG_COMBAT_SPEED_DECELERATION (3911)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

控制酒馆战棋战斗减速阶段的**减速度**——即 time scale 每秒减少的量。此 tag 的值除以 1000 后作为 `HandleCombatSpeedUp()` 协程中的减速度参数。

当战斗加速到 `BG_COMBAT_SPEED_MAX_SPEED` 后，如果剩余攻击次数降到 `BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MIN` 和 `_MAX` 之间的随机阈值以下，协程进入减速阶段。每帧将 `timeScale` 减去 `deceleration * deltaTime`，但不会低于 1.0（正常速度）。这是一个平滑减速过程，确保战斗在接近尾声时恢复到正常速度。

值的来源：此 tag 在客户端代码中仅被读取，写入方未在客户端代码中。值应为服务端下发的游戏配置参数。

### 生命周期

对局开始时从服务端获取，战斗阶段中由 `HandleCombatSpeedUp()` 每帧读取。对局过程中不会变化。

## 代码引用

### TB_BaconShop.cs — `HandleCombatSpeedUp()`（行：3061）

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
	// ...
	for (;;)
	{
		// ...
		if ((double)timeScale > 1.0 && remainingAttacks <= attacksRemainingBeforeSlowDown)
		{
			timeScale -= deceleration * Time.deltaTime;
			timeScale = Mathf.Max(1f, timeScale);
			TimeScaleMgr.Get().SetGameTimeScale(timeScale);
		}
		yield return null;
	}
```

`deceleration` 在减速循环中每帧从 `timeScale` 减去，乘以 `deltaTime` 后作为减量。下限为 1.0（正常速度）。值被除以 1000。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BG_COMBAT_SPEED_START_TIME | 3909 | 同函数——加速前的等待时间 |
| BG_COMBAT_SPEED_ACCELERATION | 3910 | 同函数——加速阶段的加速度 |
| BG_COMBAT_SPEED_MAX_SPEED | 3912 | 同函数——加速目标上限 |
| BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MIN | 3913 | 同函数——减速触发条件的随机范围下限 |
| BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MAX | 4072 | 同函数——减速触发条件的随机范围上限 |
| BG_COMBAT_SPEED_MIN_COMBAT_EVENTS_REMAINING_TO_START | 4035 | 同函数——加速启动所需的最小剩余战斗事件数 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| N | 实际减速度 = N / 1000，即每秒 timeScale 减少 N/1000，不低于 1.0 |

值由服务端配置，客户端不做写入。推测典型值在 50-500 范围（对应减速度 0.05-0.5/s）。
