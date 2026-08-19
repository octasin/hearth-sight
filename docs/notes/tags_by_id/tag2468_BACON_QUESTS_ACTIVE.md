# BACON_QUESTS_ACTIVE (2468)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards
> 🔵 客户端可验证

## 机制

BACON_QUESTS_ACTIVE 是酒馆战棋中控制"任务奖励"系统是否启用的全局开关 tag。它设置在 GameEntity（对局实体）上，客户端通过检查此 tag 来决定是否展示任务奖励相关的 UI 和行为。

客户端在两处使用此 tag：
1. **`GameState.BattlegroundsAllowQuests()`**：判断当前战棋对局是否启用了任务奖励系统。当此 tag 值非 0（通常为 1）时，结合内部标志 `m_battlegroundsAllowQuestRewards` 决定任务是否可用。
2. **`MulliganManager.IsBaconQuestsActive()`**：在英雄选择阶段检查任务是否激活，用于决定是否显示任务英雄技能相关的 UI 元素。

此 tag 与 `BACON_BUDDY_ENABLED`（伙伴系统开关）和 `BACON_TRINKETS_ACTIVE`（饰品系统开关）属于同一系列——三者分别是战棋三个子系统的启用开关。

### 值的来源

1 张卡牌（GameEntity）在 `CARD_TAG.json` 中标记为 `BACON_QUESTS_ACTIVE = 1`。服务端根据当前赛季/模式设置此 tag——任务赛季时设为非零值启用任务系统。

### 生命周期

对局开始时由服务端根据赛季配置设置，对局中不变。客户端在英雄选择阶段和对局中多次读取以控制 UI 显示。

## 代码引用

### GameState.cs — `BattlegroundsAllowQuests()`（行：167）

```csharp
public bool BattlegroundsAllowQuests()
{
    bool flag = this.m_gameEntity == null
        || this.m_gameEntity.GetTag(GAME_TAG.BACON_QUESTS_ACTIVE) != 0;
    return this.m_battlegroundsAllowQuestRewards && flag;
}
```

判断战棋对局是否启用任务系统。两层检查：（1）`m_battlegroundsAllowQuestRewards` 内部标志（客户端侧配置），（2）GameEntity 上的 `BACON_QUESTS_ACTIVE` tag 值非零（服务端侧开关）。两者都满足时才返回 true。同一文件中 `BattlegroundAllowBuddies()` 和 `BattlegroundsAllowTrinkets()` 使用完全相同的模式检查各自的开关 tag。

### MulliganManager.cs — `IsBaconQuestsActive()`（行：3977）

```csharp
private bool IsBaconQuestsActive()
{
    return GameState.Get().GetGameEntity()
        .HasTag(GAME_TAG.BACON_QUESTS_ACTIVE);
}
```

MulliganManager 在英雄选择阶段通过此方法检查任务是否激活。返回结果用于控制任务英雄技能相关 UI 的显示。同一文件中 `IsBaconBuddiesActive()` 和 `IsBaconTrinketActive()` 使用相同模式。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_BUDDY_ENABLED | 2518 | 同系列——伙伴系统启用开关，代码结构与 QUESTS_ACTIVE 完全一致 |
| BACON_TRINKETS_ACTIVE | 3740 | 同系列——饰品系统启用开关，代码结构与 QUESTS_ACTIVE 完全一致 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 任务系统未激活——任务奖励不可用 |
| 非零（通常 1） | 任务系统激活——任务奖励可用 |

## dbf

- **CARD_TAG.json**：1 条记录（GameEntity 实体），值为 1。无其他 dbf 来源。
