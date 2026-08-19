# LOCATION_ACTION_COOLDOWN (2353)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

LOCATION_ACTION_COOLDOWN 是地标（Location）卡牌使用技能后的额外冷却回合数。地标卡牌有一个基础冷却机制 `EXHAUSTED`（使用后进入 1 回合冷却），而 `LOCATION_ACTION_COOLDOWN` 是在此基础上叠加的额外冷却回合数。

总冷却回合数的计算方式为 `EXHAUSTED + LOCATION_ACTION_COOLDOWN`（见 `EntityBase.GetLocationCooldown()`）。当冷却计时归零时，`Card.cs` 中的 tag 变更处理逻辑检查冷却状态以触发 UI 刷新（`ShowExhaustedChange`）。

写入方未在客户端代码中——此 tag 的值由服务端在玩家使用地标技能后写入，客户端只读取。

### 值的来源

值由服务端控制——当玩家激活地标的技能时，服务端设置冷却值。推测 LOCATION_ACTION_COOLDOWN 先于 EXHAUSTED 递减：客户端代码中 `EXHAUSTED == 1 && LOCATION_ACTION_COOLDOWN == 0` 的条件暗示额外冷却先归零、基础冷却后归零的时序，但递减逻辑在服务端，客户端无法直接验证。客户端 `Card.cs` 的 `ShowExhaustedChange()` 方法通过此条件间接影响动画展示值，但这是读后决策，不是写 tag。

### 生命周期

地标技能被使用后，服务端写入冷却值。每回合开始时服务端递减冷却计数。对局中会随技能使用而变化。客户端在读取 tag 值来显示冷却动画和计算总冷却回合数。

## 代码引用

### EntityBase.cs — `GetLocationCooldown()`（行：484）

```csharp
public int GetLocationCooldown()
{
    return this.GetTag(GAME_TAG.EXHAUSTED) + this.GetTag(GAME_TAG.LOCATION_ACTION_COOLDOWN);
}
```

计算地标的总冷却回合数：基础冷却（EXHAUSTED）+ 额外冷却（LOCATION_ACTION_COOLDOWN）。此方法被其他系统调用以获知地标还需多少回合才能再次使用。

### Card.cs — tag 变更处理（行：3203）

```csharp
if (tag != GAME_TAG.LOCATION_ACTION_COOLDOWN)
{
    if (tag - GAME_TAG.BACON_OVERRIDE_BG_COST > 1)
    {
        goto IL_A24;
    }
    goto IL_4F7;
}
else
{
    if (this.m_entity != null
        && change.oldValue != 0
        && change.newValue == 0
        && this.m_entity.GetTag(GAME_TAG.EXHAUSTED) == 1)
    {
        this.ShowExhaustedChange(2);
        goto IL_A24;
    }
    goto IL_A24;
}
```

在 tag 变更的回调逻辑中处理 `LOCATION_ACTION_COOLDOWN` 变化：当冷却从非零值变为零（冷却完成）、且实体仍处于 EXHAUSTED 状态时，调用 `ShowExhaustedChange(2)` 刷新地标的 UI 动画状态，展示"冷却完成但仍需等待"的视觉状态。

### Card.cs — `ShowExhaustedChange()`（行：3994）

```csharp
public void ShowExhaustedChange(int val)
{
    if (!this.m_entity.IsLocation())
    {
        bool exhausted = val == 1;
        this.ShowExhaustedChange(exhausted);
        return;
    }
    if (this.m_entity.GetCurrentHealth() <= 0)
    {
        return;
    }
    if (this.m_entity.GetTag(GAME_TAG.EXHAUSTED) == 1
        && this.m_entity.GetTag(GAME_TAG.LOCATION_ACTION_COOLDOWN) == 0)
    {
        val = 2;
    }
    base.StartCoroutine(this.PlayLocationAnimation(val));
}
```

地标动画状态控制方法。当地标实体处于 `EXHAUSTED == 1` 且 `LOCATION_ACTION_COOLDOWN == 0`（额外冷却已完成，只剩基础冷却）时，将动画参数设为 2，触发特定的位置动画。非地标实体的 EXHAUSTED 变化走简化路径。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXHAUSTED | 43 | 地标基础冷却状态——总冷却 = EXHAUSTED + LOCATION_ACTION_COOLDOWN |
| LOCATION_ACTION_COST | 2352 | 同枚举区间——地标技能费用，语义相关 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无额外冷却（冷却已完成或未触发） |
| >0 | 还需等待的额外冷却回合数 |

## dbf

dbf 无记录——此 tag 为纯运行时 tag，值由服务端根据具体地标卡牌的能力动态计算（不同地标可能有不同的技能冷却回合数），不在静态数据表中预设。
