# NUM_OPTIONS_PLAYED_THIS_TURN (358)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards

## 机制

NUM_OPTIONS_PLAYED_THIS_TURN 是一个数值 tag，挂载在玩家（Player）实体上，记录当前回合该玩家已打出的"选项"（options，即卡牌/行动）数量。

触发时机：在 `AIDebugDisplay` 的 AI 调试信息查找逻辑中读取——当非友方玩家回合时，从对手玩家实体读取 `NUM_OPTIONS_PLAYED_THIS_TURN + 1` 作为 moveID（操作序号），用于匹配对应的 AI 调试信息条目。此 tag 在此上下文中作为"已打出的操作计数"使用，帮助调试 UI 将当前操作序号与该回合的历史操作记录对齐。

值的来源：dbf 无记录（纯运行时 tag）。推测由服务端在每回合玩家打出卡牌/行动时递增。此 tag 的消费端代码仅出现在 AI 调试工具（AIDebugDisplay.cs）中，表明它是为开发和调试目的暴露的运行时计数器，而非影响游戏逻辑的核心 tag。写入方未在客户端代码中。

## 代码引用

### AIDebugDisplay.cs -- AI 调试信息查找（行：65-69）
```csharp
AIDebugInformation aidebugInformation = null;
if (!gameState.IsFriendlySidePlayerTurn())
{
    int currentTurn = gameState.GetGameEntity().GetTag(GAME_TAG.TURN);
    int moveID = gameState.GetOpposingSidePlayer().GetTag(GAME_TAG.NUM_OPTIONS_PLAYED_THIS_TURN) + 1;
```
在 AI 调试显示中，获取对手玩家当前回合已打出的操作数，加 1 得到当前操作序号。此序号与 `TURN` tag（当前回合数）一起用于从调试信息列表中查找匹配的 AI 决策记录。

### GAME_TAG.cs -- 枚举定义（行：1135）
```csharp
NUM_OPTIONS_PLAYED_THIS_TURN = 358,
```

## 关联 tag

无明确关联 tag。此 tag 仅出现在 AI 调试代码中，与游戏核心逻辑 tag 无已知功能关联。

## 值语义

**类型**：数值（推测为整数计数器）

| 值 | 含义 |
|----|------|
| 0 | 当前回合尚未打出任何操作（回合初默认值） |
| >0 | 当前回合已打出的操作数量 |

推测基于：代码中作为 +1 后得到当前 moveID，dbf 无记录（纯运行时 tag）。寄存器式的递增计数器。具体值域和重置时机（是否每回合归零）未在客户端代码中验证。
