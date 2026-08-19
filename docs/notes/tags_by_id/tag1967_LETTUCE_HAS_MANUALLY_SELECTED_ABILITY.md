# LETTUCE_HAS_MANUALLY_SELECTED_ABILITY (1967)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

LETTUCE_HAS_MANUALLY_SELECTED_ABILITY 是佣兵战纪（Mercenaries）模式中使用的 tag，标记一个佣兵单位是否**手动选择过技能**。此 tag 与 `HasSelectedLettuceAbility()` 方法配合使用，用于判断是否需要自动为佣兵选择技能。

当该 tag 存在时（值为 true/1），表示玩家已经为该佣兵手动选择过技能，系统不需要自动代选。反之，如果佣兵没有此 tag 且 `HasSelectedLettuceAbility()` 返回 false，则该佣兵会被加入待自动选择技能的列表。

### 值的来源

值由服务端/游戏逻辑写入——客户端仅通过 HasTag 检查。写入方未在客户端代码中暴露。

### 生命周期

推测：当玩家在佣兵战纪中首次手动选择一个技能后，服务端为该佣兵设置此 tag。此后该佣兵不再被自动代选技能。

## 代码引用

### LettuceMissionEntity.cs — 自动技能选择逻辑（行：387）

```csharp
foreach (Card card in zonePlay.GetCards())
{
    global::Entity entity = card.GetEntity();
    if (entity != null
        && entity.IsMinion()
        && entity.GetController() != null
        && entity.GetController().IsTeamLeader()
        && (!entity.HasSelectedLettuceAbility()
            || !entity.HasTag(GAME_TAG.LETTUCE_HAS_MANUALLY_SELECTED_ABILITY)))
    {
        list.Add(card);
    }
}
```

此方法收集需要自动选择技能的佣兵列表。判断条件：佣兵是 minion、属于领队玩家（IsTeamLeader）、且（未选择过佣兵技能 `!HasSelectedLettuceAbility()` **或** 没有手动选择标记 `!HasTag(LETTUCE_HAS_MANUALLY_SELECTED_ABILITY)`）。

逻辑解读：只要佣兵曾经手动选择过技能（HasTag 为 true），即使 `HasSelectedLettuceAbility()` 在当前状态下返回 false，也不会被加入自动代选列表。该 tag 充当"跳过自动代选"的永久标记。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_SELECTED_ABILITY_QUEUE_ORDER | 1991 | 同属佣兵技能系统——控制技能的选择顺序 |

## 值语义

**类型**：布尔标记

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 佣兵未手动选择过技能，可能被自动代选 |
| 1 | 佣兵已手动选择过技能，不再自动代选 |

**dbf**：无 dbf 记录——纯运行时 tag，由游戏逻辑动态设置。
