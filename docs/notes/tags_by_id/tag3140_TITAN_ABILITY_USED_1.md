# TITAN_ABILITY_USED_1 (3140)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 5 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

TITAN_ABILITY_USED_1 标记泰坦（Titan）随从的第一个技能是否已被使用。泰坦随从拥有三个独立的技能，每个技能使用后对应的 TITAN_ABILITY_USED_N tag 被设为 1，表示该技能已被消耗。

三个 tag（1/2/3）共享相同的消费模式：

**Entity 标签变更处理**（行 436-437、2992-2993）：当 TITAN_ABILITY_USED_1 变化时，调用 `SetRealTimeTitanAbilityUsed1(change.Value)` 实时更新泰坦技能状态。

**Actor 视觉效果**（行 5593-5596）：当此 tag 被设置为非零值时，向 PlayMaker FSM 组件发送 `DeactivateLeftPip` 事件——在 UI 上禁用左侧的技能点指示器，表示技能 1 已使用。

**TagVisualConfiguration**（行 650）：`HAS_USABLE_TITAN_ABILITY` 条件检查：如果实体是泰坦且三个技能中**至少有一个未被使用**，则 flag = true。三个 TITAN_ABILITY_USED tag 全部为 1 时，泰坦没有可用技能。

dbf 中无记录——该 tag 由服务端在玩家使用泰坦技能时动态写入。

GAME_TAG.cs 中 `TITAN_ABILITY_USED_1 = 3140`，2 和 3 紧随其后自动递增（= 3141、3142）。

### 值的来源

推测由服务端 power 脚本在玩家激活泰坦技能 1 时写入实体。客户端仅消费（HasTag 检查和 switch case 匹配）。

### 生命周期

泰坦技能 1 被使用时由服务端写入。在 Entity 标签变更处理、Actor 视觉效果更新、TagVisualConfiguration 可用性判断中被消费。对局中值为 0（未使用）和 1（已使用）——一旦设为 1，不会重置。

## 代码引用

### Entity.cs — tag change handler（行：434-444）

```csharp
switch (tag)
{
case GAME_TAG.TITAN_ABILITY_USED_1:
    this.SetRealTimeTitanAbilityUsed1(change.Value);
    return;
case GAME_TAG.TITAN_ABILITY_USED_2:
    this.SetRealTimeTitanAbilityUsed2(change.Value);
    return;
case GAME_TAG.TITAN_ABILITY_USED_3:
    this.SetRealTimeTitanAbilityUsed3(change.Value);
    return;
```

消费代码：三个 tag 的 switch case——tag 变更时同步更新各技能的状态。

### Entity.cs — TITAN_ABILITY_USED 范围检查（行：1109）

```csharp
else if (tag - GAME_TAG.TITAN_ABILITY_USED_1 > 2)
{
    if (tag - GAME_TAG.BACON_FIRST_TRINKET_DATABASE_ID > 2)
    {
        if (tag - GAME_TAG.BACON_HERO_FIRST_TRINKET_LEADERBOARD_SDN1 > 2)
        {
            return;
        }
```

消费代码：通过 `tag - TITAN_ABILITY_USED_1 > 2` 做范围检查——如果变更的 tag ID 超出 TITAN_ABILITY_USED_1/2/3 的范围（即差值 > 2），则进入下一个条件分支。这利用了三个 tag 的枚举值是连续整数的特性来高效分组判断。

### Actor.cs — 视觉效果控制（行：5588-5606）

```csharp
if (newValue == 0)
{
    component.SendEvent("Birth");
    return;
}
if (tagChanged == GAME_TAG.TITAN_ABILITY_USED_1)
{
    component.SendEvent("DeactivateLeftPip");
    return;
}
if (tagChanged == GAME_TAG.TITAN_ABILITY_USED_2)
{
    component.SendEvent("DeactivateCenterPip");
    return;
}
if (tagChanged == GAME_TAG.TITAN_ABILITY_USED_3)
{
    component.SendEvent("DeactivateRightPip");
}
```

消费代码：值变为非零时触发对应 pip 的禁用动画——技能 1→左侧、技能 2→中间、技能 3→右侧。

### TagVisualConfiguration.cs — 可用技能判断（行：646-654）

```csharp
case TagVisualActorCondition.HAS_USABLE_TITAN_ABILITY:
{
    flag = false;
    Entity entity3 = card.GetEntity();
    if (entity3 != null && entity3.IsTitan() && (!entity3.HasTag(GAME_TAG.TITAN_ABILITY_USED_1) || !entity3.HasTag(GAME_TAG.TITAN_ABILITY_USED_2) || !entity3.HasTag(GAME_TAG.TITAN_ABILITY_USED_3)))
    {
        flag = true;
    }
    break;
}
```

消费代码：三个 tag 均未设置 → 全部可用。至少有一个未使用 → 仍有可用技能。三个全用 → flag = false（无可用技能）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TITAN_ABILITY_USED_2 | 3141 | 同一系统——标记泰坦技能 2 的使用状态，共享所有消费代码 |
| TITAN_ABILITY_USED_3 | 3142 | 同一系统——标记泰坦技能 3 的使用状态，共享所有消费代码 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 泰坦技能 1 已被使用——左侧 pip 禁用 |
| 0 | 泰坦技能 1 尚未使用——仍可选择 |
