# LETTUCE_MERCENARIES_TO_NOMINATE (1705)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag）

## 机制

此 tag 标记佣兵战棋模式中，某个玩家**仍有待提名的佣兵**。它是一个布尔值 tag，存储在 Player entity 上，用于驱动 UI 中的提名相关显示。

两处消费：

- **对手假手显示**（`LettuceFakeHandController.ShouldShowOpposingFakeHand`）：遍历对手玩家列表，如果任一对手有此 tag，则显示对手的"假手"（fake hand）——即对手的佣兵卡牌在选区中以模拟手牌形式展示。
- **提名提示文本**（`LettuceMercNominationToastTextPicker.GetToastTextState`）：在第二回合及以后，检查己方玩家是否有此 tag。如果有 → 显示"替换"（Replace）文本；如果没有 → 显示"重新排序"（Reorder）文本。第一回合不受此 tag 影响，始终显示"提名"（Nominate）。

值的来源：dbf 无记录——纯运行时 tag。推测由服务端在佣兵对局中根据佣兵选择状态动态设置。

## 代码引用

### LettuceFakeHandController.cs — `ShouldShowOpposingFakeHand()`（行：16）

```csharp
using (List<Player>.Enumerator enumerator = GameState.Get().GetOpposingPlayers().GetEnumerator())
{
    while (enumerator.MoveNext())
    {
        if (enumerator.Current.HasTag(GAME_TAG.LETTUCE_MERCENARIES_TO_NOMINATE))
        {
            return true;
        }
    }
}
return false;
```

检查对手玩家是否有此 tag——如果有，触发对手假手显示。假手效果是将对手的佣兵卡牌以 SUMMON_IN 动画展示在手牌区域中。

### LettuceMercNominationToastTextPicker.cs — `GetToastTextState()`（行：25）

```csharp
if (gameEntity.GetTag(GAME_TAG.TURN) > 1)
{
    Player localSidePlayer = gameState.GetLocalSidePlayer();
    if (localSidePlayer != null)
    {
        if (localSidePlayer.HasTag(GAME_TAG.LETTUCE_MERCENARIES_TO_NOMINATE))
        {
            return LettuceMercNominationToastTextPicker.TextState.Replace;
        }
        return LettuceMercNominationToastTextPicker.TextState.Reorder;
    }
}
return LettuceMercNominationToastTextPicker.TextState.Nominate;
```

第一回合（TURN ≤ 1）→ Nominate；第二回合+ 有此 tag → Replace；第二回合+ 无此 tag → Reorder。三种文本状态驱动佣兵选择提示的不同措辞。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_MAX_IN_PLAY_MERCENARIES | 1704 | 此 tag 标记"是否有待提名的佣兵"（质），LETTUCE_MAX_IN_PLAY_MERCENARIES 标记"最大可提名数量"（量）。两者协同用于佣兵提名流程 |
| ACTION_STEP_TYPE | 1700 | 提名流程在 MERCENARY_SELECTION 阶段进行，此 tag 的消费与 ACTION_STEP_TYPE 的阶段切换配合 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0（无此 tag） | 无待提名的佣兵——已全部提名完成。在第二轮+ 触发 "Reorder" 提示文本 |
| 1（有此 tag） | 仍有待提名的佣兵。触发对手假手显示 + "Replace" 提示文本 |

dbf 无记录。此 tag 存储在 Player entity 上。
