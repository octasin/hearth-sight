# ALLOW_MOVE_MINION (1356)

## 机制

此 tag 设置在 GameEntity 上，控制对局中是否允许玩家交互性地移动场上随从。当 GameEntity 携带此 tag 时，满足条件的随从可以被玩家拖动/点击来重新排列位置。

客户端在三个位置消费此 tag：
1. **Card.cs** `DetermineActorState()`：为可移动随从设置特殊的 actor 状态（高亮/可交互外观）。
2. **InputManager.cs** 点击处理：玩家点击随从时，若对局允许移动且该随从无 `CANT_MOVE_MINION` tag，则进入移动交互流程。
3. **LettuceMissionEntity.cs** `ShouldSuppressOptionHighlight()`：当此 tag 激活时，不抑制选项高亮——确保可移动随从有正常的交互反馈。

此 tag 与 `ALLOW_MOVE_BACON_SPELL` 并列检查，后者为战棋法术提供相同的能力。

### 值的来源

CARD_TAG 中无记录（0 条）。此 tag 由对局逻辑（MissionEntity 子类或服务端）在需要允许随从移动的模式中设置，客户端仅消费不产生。

### 生命周期

对局初始化时设置（如特定模式/乱斗开始时）。对局期间保持不变。客户端在每次需要判断随从是否可交互时读取此 tag。

## 代码引用

### Card.cs — `DetermineActorState()`（行：5450-5452）
```csharp
bool flag6 = state.GetGameEntity().HasTag(GAME_TAG.ALLOW_MOVE_MINION) && this.m_entity.IsMinion();
bool flag7 = state.GetGameEntity().HasTag(GAME_TAG.ALLOW_MOVE_BACON_SPELL) && this.m_entity.IsBaconSpell();
if (!flag3 || (!flag6 && !flag7))
```
判断随从是否可以移动：GameEntity 有 ALLOW_MOVE_MINION 且实体为随从时，`flag6` 为 true，影响后续 actor 状态设置。

### InputManager.cs — 点击实体处理（行：3367-3372）
```csharp
if ((gameEntity.HasTag(GAME_TAG.ALLOW_MOVE_MINION) && clickedEntity.IsMinion()) || 
    (gameEntity.HasTag(GAME_TAG.ALLOW_MOVE_BACON_SPELL) && clickedEntity.IsBaconSpell()))
{
    if ((card != null && !card.IsInputEnabled()) || clickedEntity.HasTag(GAME_TAG.CANT_MOVE_MINION))
    {
        return;
    }
```
玩家点击随从时：先检查 GameEntity 是否允许移动 + 实体是否随从，再排除输入禁用或携带 CANT_MOVE_MINION 的实体，符合条件才进入移动流程。

### LettuceMissionEntity.cs — `ShouldSuppressOptionHighlight()`（行：654-658）
```csharp
public override bool ShouldSuppressOptionHighlight(global::Entity entity)
{
    if (GameState.Get().GetGameEntity().HasTag(GAME_TAG.ALLOW_MOVE_MINION))
    {
        return false;
    }
```
当 ALLOW_MOVE_MINION 激活时，不抑制选项高亮——确保可移动随从有正常的视觉交互反馈。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ALLOW_MOVE_BACON_SPELL | 1364 | 并列检查——为战棋法术提供相同的移动能力 |
| CANT_MOVE_MINION | 1363 | 对立 tag——个别随从即使对局允许移动，有此 tag 也会被阻止 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或未设置 | 对局中不允许移动随从（默认） |
| 1 | 对局中允许移动随从 |

## 未确认汇总

| # | 未确认事项 | 原因 | 已知线索 |
|---|-----------|------|---------|
| 1 | 具体哪些模式/乱斗设置此 tag | 客户端仅 HasTag 消费，无设置逻辑 | 代码中 LettuceMissionEntity 引用了此 tag，暗示佣兵模式可能使用 |
| 2 | tag 由服务端还是 MissionEntity 子类设置 | 客户端无 SetTag，LettuceMissionEntity 仅消费不设置 | 可能是特定 MissionEntity 子类的配置或服务端推送 |
