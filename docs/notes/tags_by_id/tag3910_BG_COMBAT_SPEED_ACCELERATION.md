# BG_COMBAT_SPEED_ACCELERATION (3910)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

控制酒馆战棋战斗加速阶段的**加速度**——即 time scale 每秒增加的量。此 tag 的值除以 1000 后作为 `HandleCombatSpeedUp()` 协程中的加速度参数。

当战斗进入加速阶段后（经过 `BG_COMBAT_SPEED_START_TIME` 的等待期，且剩余战斗事件足够），协程每帧将 `timeScale` 增加 `acceleration * deltaTime`，直至达到 `BG_COMBAT_SPEED_MAX_SPEED` 上限。这是一种平滑加速机制，避免战斗突然变快。

值的来源：此 tag 在客户端代码中仅被读取，写入方未在客户端代码中。值应为服务端下发的游戏配置参数，在酒馆战棋对局开始时设定。

### 生命周期

对局开始时从服务端获取，战斗阶段中由 `HandleCombatSpeedUp()` 每帧读取。对局过程中不会变化。

## 代码引用

### TB_BaconShop.cs — `HandleCombatSpeedUp()`（行：3060）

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
	// ... 等待 startTime 期间 ...
	while (timeScale < maxSpeed && remainingAttacks > attacksRemainingBeforeSlowDown)
	{
		// ...
		timeScale += acceleration * Time.deltaTime;
		timeScale = Mathf.Min(maxSpeed, timeScale);
		TimeScaleMgr.Get().SetGameTimeScale(timeScale);
		yield return null;
	}
```

`acceleration` 在加速循环中每帧累加到 `timeScale`，乘以 `deltaTime` 后作为增量。值被除以 1000，因此 tag 值 100 表示实际加速度 0.1/s。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BG_COMBAT_SPEED_START_TIME | 3909 | 同函数——加速前的等待时间 |
| BG_COMBAT_SPEED_DECELERATION | 3911 | 同函数——减速阶段的减速度 |
| BG_COMBAT_SPEED_MAX_SPEED | 3912 | 同函数——加速上限，timeScale 不超过此值 |
| BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MIN | 3913 | 同函数——减速触发条件的随机范围下限 |
| BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MAX | 4072 | 同函数——减速触发条件的随机范围上限 |
| BG_COMBAT_SPEED_MIN_COMBAT_EVENTS_REMAINING_TO_START | 4035 | 同函数——加速启动所需的最小剩余战斗事件数 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| N | 实际加速度 = N / 1000，即每秒 timeScale 增加 N/1000 |

值由服务端配置，客户端不做写入。推测典型值在 50-500 范围（对应加速度 0.05-0.5/s）。
