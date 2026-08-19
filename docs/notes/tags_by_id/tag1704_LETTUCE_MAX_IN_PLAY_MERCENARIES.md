# LETTUCE_MAX_IN_PLAY_MERCENARIES (1704)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag）

## 机制

此 tag 标记佣兵战棋（Lettuce）模式中，己方玩家**同时在场上的最大佣兵数量**。它是存储在当前玩家（Player entity）上的一个整数值，用于限制佣兵提名（nomination）和目标选择阶段可部署的佣兵数量。

在 `LettuceMissionEntity` 中有两处使用：

- **结束回合按钮文本**（`GetAlternativeEndTurnButtonText`）：读取此值，与已提名和替补佣兵总数取最小值。如果已提名数量少于这个上限，显示"选择佣兵"按钮文本；否则显示"准备"按钮。
- **结束回合按钮"无更多操作"状态**（`ShouldOverwriteEndTurnButtonNoMorePlaysState`）：在 MERCENARY_SELECTION 阶段，如果已提名数量 ≥ 此上限，则标记 `hasNoMorePlay = true`，表示"已无更多可操作"。

值的来源：dbf 无记录——纯运行时 tag。推测由服务端在佣兵对局开始时根据游戏规则设置。

## 代码引用

### LettuceMissionEntity.cs — `GetAlternativeEndTurnButtonText()`（行：860）

```csharp
int nominatedMercenariesCount = this.GetNominatedMercenariesCount();
int benchedMercenariesCount = this.GetBenchedMercenariesCount();
int num = GameState.Get().GetLocalSidePlayer().GetTag(GAME_TAG.LETTUCE_MAX_IN_PLAY_MERCENARIES);
num = Math.Min(nominatedMercenariesCount + benchedMercenariesCount, num);
if (nominatedMercenariesCount < num)
{
    myTurnText = GameStrings.Format("GAMEPLAY_LETTUCE_MERCENARY_SELECT_BUTTON", ...);
```

从己方玩家实体读取最大可上场佣兵数，与可用佣兵总数取 min。当提名不足时显示"选择佣兵"按钮。

### LettuceMissionEntity.cs — `ShouldOverwriteEndTurnButtonNoMorePlaysState()`（行：895）

```csharp
int nominatedMercenariesCount = this.GetNominatedMercenariesCount();
int benchedMercenariesCount = this.GetBenchedMercenariesCount();
int num = GameState.Get().GetLocalSidePlayer().GetTag(GAME_TAG.LETTUCE_MAX_IN_PLAY_MERCENARIES);
num = Math.Min(benchedMercenariesCount + nominatedMercenariesCount, num);
if (nominatedMercenariesCount >= num)
{
    hasNoMorePlay = true;
    return true;
}
```

在佣兵选择阶段，如果已提名数量达到上限，标记为"无更多操作"。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ACTION_STEP_TYPE | 1700 | 此 tag 的检查在 MERCENARY_SELECTION 阶段才触发，在 DEFAULT 阶段不读取 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 具体数值 | 最大可同时在场上的佣兵数量 |

dbf 无记录。此 tag 存储在 Player entity 上，推测由服务端设置。
