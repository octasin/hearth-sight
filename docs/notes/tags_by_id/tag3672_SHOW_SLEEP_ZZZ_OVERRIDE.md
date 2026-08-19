# SHOW_SLEEP_ZZZ_OVERRIDE (3672)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

此 tag 强制一张随从显示"睡眠 ZZZ"视觉效果。在炉石传说中，刚被打出的随从通常处于"睡眠"状态（不能攻击，显示 ZZZ 动画）。正常的睡眠判定条件比较复杂——需要同时检查"在场回合数"、"本回合攻击次数"、冲锋/突袭状态等多个条件。

携带 `SHOW_SLEEP_ZZZ_OVERRIDE` 的随从直接绕过所有常规睡眠判定条件，强制显示 ZZZ 效果。此 tag 在 `EntityBase.IsAsleep()` 方法中作为短路条件——排在所有复杂判断之前：

```
HasTag(SHOW_SLEEP_ZZZ_OVERRIDE) → 直接返回 true（显示睡眠）
```

此 tag 用于特殊场景（如某些卡牌效果需要让已经在场多回合的随从重新显示睡眠状态），绕过常规的"第一回合 + 未攻击"判定逻辑。

### 值的来源

dbf 无记录（`_query_dbf_tag.py` 返回 0）。推测由服务端根据卡牌效果在运行时设置。写入方未在客户端代码中。

### 生命周期

对局中可变。当服务端授予或移除睡眠覆盖效果时，此 tag 在运行时被设置或清除。客户端通过 `HasTag` 实时读取，每次调用 `IsAsleep()` 时重新判断。

## 代码引用

### EntityBase.cs — `IsAsleep()`（行：328）
```csharp
public bool IsAsleep()
{
	return this.HasTag(GAME_TAG.SHOW_SLEEP_ZZZ_OVERRIDE) || (this.GetNumTurnsInPlay() == 0 && this.GetNumAttacksThisTurn() == 0 && !this.HasCharge() && !this.HasTag(GAME_TAG.NON_KEYWORD_CHARGE) && !this.HasRush() && !this.ReferencesAutoAttack() && !this.HasTag(GAME_TAG.UNTOUCHABLE) && !this.IsLocation() && (GameState.Get() == null || GameState.Get().GetGameEntity() == null || GameState.Get().GetBooleanGameOption(GameEntityOption.ALLOW_SLEEP_FX)) && !this.IsTitan());
}
```

`IsAsleep()` 的核心逻辑（行 328）：`SHOW_SLEEP_ZZZ_OVERRIDE` 作为短路条件排在第一位（`||` 运算符左侧）。如果此 tag 存在，直接返回 true，不执行后续复杂的睡眠判定链。

正常的睡眠判定（`||` 右侧）需要全部满足：
- 出场 0 回合
- 本回合未攻击
- 无冲锋（`HasCharge()`）
- 无 `NON_KEYWORD_CHARGE`
- 无突袭（`HasRush()`）
- 无自动攻击引用
- 非 `UNTOUCHABLE`
- 非地标（`!IsLocation()`）
- 睡眠特效开关开启
- 非泰坦（`!IsTitan()`）

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| NON_KEYWORD_CHARGE | 3968 | 同一 `IsAsleep()` 方法中排除的条件——有非关键字冲锋的随从不显示睡眠 |
| UNTOUCHABLE | 448 | 同一方法中排除的条件——不可选中随从不显示睡眠 |
| TITAN | 2772 | 同一方法中排除的条件——泰坦随从不显示睡眠 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| HasTag 为 true | 强制显示 ZZZ 睡眠视觉效果（绕过所有常规睡眠判定） |
| HasTag 为 false | 走常规 `IsAsleep()` 多条件判定 |
