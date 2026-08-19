# BG_COMBAT_SPEED_MAX_SPEED (3912)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

控制酒馆战棋战斗加速的**最大速度上限**。此 tag 的值除以 1000 后作为 `HandleCombatSpeedUp()` 协程中 `timeScale` 不能超过的阈值。

在加速阶段，`timeScale` 每帧增加直至达到此上限。当 `maxSpeed` 被命中后，`timeScale` 不再增加，战斗以最大速度运行。这个上限确保战斗不会无限加速。

值的来源：此 tag 在客户端代码中仅被读取，写入方未在客户端代码中。值应为服务端下发的游戏配置参数。

### 生命周期

对局开始时从服务端获取，战斗阶段中由 `HandleCombatSpeedUp()` 每帧检查。对局过程中不会变化。

## 代码引用

### TB_BaconShop.cs — `HandleCombatSpeedUp()`（行：3062）

```csharp
private IEnumerator HandleCombatSpeedUp()
{
	int startTime = base.GetTag(GAME_TAG.BG_COMBAT_SPEED_START_TIME);
	float acceleration = (float)base.GetTag(GAME_TAG.BG_COMBAT_SPEED_ACCELERATION) / 1000f;
	float deceleration = (float)base.GetTag(GAME_TAG.BG_COMBAT_SPEED_DECELERATION) / 1000f;
	float maxSpeed = (float)base.GetTag(GAME_TAG.BG_COMBAT_SPEED_MAX_SPEED) / 1000f;
	// ...
	while (timeScale < maxSpeed && remainingAttacks > attacksRemainingBeforeSlowDown)
	{
		// ...
		timeScale += acceleration * Time.deltaTime;
		timeScale = Mathf.Min(maxSpeed, timeScale);
		TimeScaleMgr.Get().SetGameTimeScale(timeScale);
		yield return null;
	}
```

`maxSpeed` 作为加速循环的退出条件（`timeScale < maxSpeed`）和上限约束（`Mathf.Min(maxSpeed, timeScale)`）。值被除以 1000，因此 tag 值 2000 表示最大 timeScale 为 2.0。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BG_COMBAT_SPEED_START_TIME | 3909 | 同函数——加速前的等待时间 |
| BG_COMBAT_SPEED_ACCELERATION | 3910 | 同函数——决定多快达到此上限 |
| BG_COMBAT_SPEED_DECELERATION | 3911 | 同函数——从此上限减速回落 |
| BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MIN | 3913 | 同函数——决定保持最大速度多久后开始减速 |
| BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MAX | 4072 | 同函数——减速触发条件的随机范围上限 |
| BG_COMBAT_SPEED_MIN_COMBAT_EVENTS_REMAINING_TO_START | 4035 | 同函数——加速启动所需的最小剩余战斗事件数 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| N | 最大 timeScale = N / 1000，timeScale 不会超过此值 |

值由服务端配置，客户端不做写入。推测典型值在 1500-3000 范围（对应 1.5x-3.0x 速度）。
