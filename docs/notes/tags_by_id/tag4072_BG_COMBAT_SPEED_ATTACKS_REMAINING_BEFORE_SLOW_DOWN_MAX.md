# BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MAX (4072)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

控制酒馆战棋战斗减速触发条件的**随机范围上限**。与 `BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MIN` (3913) 组成随机区间 `[MIN, MAX]`，当战斗剩余攻击次数落入此区间时开始减速。

在 `HandleCombatSpeedUp()` 中：`attacksRemainingBeforeSlowDown = Random.Range(tag_min, tag_max)`，每次协程启动时生成一个随机阈值。战斗进行到剩余攻击次数 ≤ 此阈值时，从加速阶段切换到减速阶段。

随机化确保不同战斗的减速时机略有差异，避免所有战斗在同一时刻减速的单调感。

值的来源：此 tag 在客户端代码中仅被读取，写入方未在客户端代码中。值应为服务端下发的游戏配置参数。

## 代码引用

### TB_BaconShop.cs — `HandleCombatSpeedUp()`（行：3064）

```csharp
int tag = base.GetTag(GAME_TAG.BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MIN);
int tag2 = base.GetTag(GAME_TAG.BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MAX);
int attacksRemainingBeforeSlowDown = UnityEngine.Random.Range(tag, tag2);
// ...
while (timeScale < maxSpeed && remainingAttacks > attacksRemainingBeforeSlowDown)
{
	// 加速——攻击次数充足，继续加速
}
for (;;)
{
	if ((double)timeScale > 1.0 && remainingAttacks <= attacksRemainingBeforeSlowDown)
	{
		// 减速——攻击次数降到阈值以下
	}
}
```

此 tag 作为 `Random.Range` 的上限参数，与 3913 一起生成随机减速触发阈值。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BG_COMBAT_SPEED_START_TIME | 3909 | 同函数 |
| BG_COMBAT_SPEED_ACCELERATION | 3910 | 同函数 |
| BG_COMBAT_SPEED_DECELERATION | 3911 | 同函数 |
| BG_COMBAT_SPEED_MAX_SPEED | 3912 | 同函数 |
| BG_COMBAT_SPEED_ATTACKS_REMAINING_BEFORE_SLOW_DOWN_MIN | 3913 | 配对——随机范围下限 |
| BG_COMBAT_SPEED_MIN_COMBAT_EVENTS_REMAINING_TO_START | 4035 | 同函数——加速启动门槛 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| N | 减速触发阈值的随机上限——Random.Range(MIN, N) |

值由服务端配置，客户端不做写入。推测典型值在 3-10 范围。
