# BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MIN (3913)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

控制酒馆战棋战斗减速触发条件的**随机范围下限**。此 tag 与 `BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MAX`（4072）组成一个随机区间，当战斗剩余攻击次数落入此区间时开始减速。

在 `HandleCombatSpeedUp()` 中，`UnityEngine.Random.Range(tag, tag2)` 取此 tag（min）和 4072（max）之间的随机整数作为实际减速阈值 `attacksRemainingBeforeSlowDown`。每次协程启动时重新随机，因此不同战斗的减速时机略有差异。这个随机化机制避免了所有战斗在同一节奏减速，增加了视觉多样性。

值的来源：此 tag 在客户端代码中仅被读取，写入方未在客户端代码中。值应为服务端下发的游戏配置参数。

### 生命周期

对局开始时从服务端获取，`HandleCombatSpeedUp()` 协程启动时读取一次用于计算随机阈值。对局过程中不会变化。

## 代码引用

### TB_BaconShop.cs — `HandleCombatSpeedUp()`（行：3063）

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
	while (timeScale < maxSpeed && remainingAttacks > attacksRemainingBeforeSlowDown)
	{
		// 加速阶段——攻击次数足够多，继续加速
	}
	for (;;)
	{
		// ...
		if ((double)timeScale > 1.0 && remainingAttacks <= attacksRemainingBeforeSlowDown)
		{
			// 减速阶段——攻击次数降到阈值以下，开始降速
			timeScale -= deceleration * Time.deltaTime;
			timeScale = Mathf.Max(1f, timeScale);
		}
	}
```

此 tag 作为 `Random.Range` 的下限参数（第二个参数），与 4072 一起生成随机的减速触发阈值。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BG_COMBAT_SPEED_START_TIME | 3909 | 同函数——加速前的等待时间 |
| BG_COMBAT_SPEED_ACCELERATION | 3910 | 同函数——加速阶段的加速度 |
| BG_COMBAT_SPEED_DECELERATION | 3911 | 同函数——减速阶段的减速度 |
| BG_COMBAT_SPEED_MAX_SPEED | 3912 | 同函数——加速达到的速度上限 |
| BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MAX | 4072 | 同函数——随机范围上限，与此 tag 共同决定减速阈值 |
| BG_COMBAT_SPEED_MIN_COMBAT_EVENTS_REMAINING_TO_START | 4035 | 同函数——加速启动所需的最小剩余战斗事件数 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| N | 减速触发阈值的随机下限——剩余攻击次数 ≤ Random.Range(N, MAX) 时开始减速 |

值由服务端配置，客户端不做写入。推测典型值在 1-5 范围（剩余 1-5 次攻击时触发减速）。
