# BG_COMBAT_SPEED_START_TIME (3909)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

BG_COMBAT_SPEED_START_TIME 是酒馆战棋战斗加速系统的参数 tag——控制战斗开始后多少秒开始加速动画。在 TB_BaconShop 的 HandleCombatSpeedUp 协程中读取，与一组相关 tag 配合控制战斗加速曲线：

- **START_TIME**：战斗开始后等待此秒数才开始加速
- **ACCELERATION**：加速度（除以 1000）
- **DECELERATION**：减速度（除以 1000）
- **MAX_SPEED**：最大速度（除以 1000）

协程根据这些参数逐步调整战斗动画播放速度，在保证可观看性的前提下缩短战斗时间。

### 值的来源

推测由服务端根据对局设置（可能由 GameEntity 携带）。dbf 无记录。

### 生命周期

仅在 HandleCombatSpeedUp 协程中读取一次作为参数。推测值在对局中不变。

## 代码引用

### TB_BaconShop.cs — `HandleCombatSpeedUp()` 协程（行 3057-3069）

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
	float timer = 0f;
	int remainingAttacks = 0;
	int remainingCombatEvents = 0;
```

战斗加速协程的初始化——读取 START_TIME 决定加速的开始延迟。同组还有 ACCELERATION、DECELERATION、MAX_SPEED 等参数，以及根据剩余攻击数和 combat events 数的减速触发条件。这是一个完整的战斗速度曲线控制系统。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BG_COMBAT_SPEED_ACCELERATION | 3910 | 同组——战斗加速曲线的加速度参数 |
| BG_COMBAT_SPEED_MAX_SPEED | 3912 | 同组——战斗加速的最大速度上限 |

## 值语义

**类型**：数值（秒）

| 值 | 含义 |
|----|------|
| 0 | 战斗立即开始加速 |
| >0 | 战斗开始后等待此秒数才开始加速 |

## dbf

无记录。值为运行时由服务端配置的战斗加速参数。
