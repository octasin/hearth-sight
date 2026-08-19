# ACTION_STEP_TYPE (1700)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 4 files, 9 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag）

## 机制

ACTION_STEP_TYPE 是一个枚举 tag，区分佣兵（Lettuce / Mercenaries）模式下"主行动阶段"内的子步骤类型。它挂载在 GameEntity 上，由服务端在回合不同阶段写入。客户端只读取、不写入。

枚举有两个值：
- **DEFAULT (0)** — 普通的行动阶段。玩家可以选佣兵、施放技能。
- **LETTUCE_MERCENARY_SELECTION (1)** — 佣兵选择子阶段。此阶段玩家从备战席选择出战的佣兵。

tag 值与 STEP tag 配合工作：当 `STEP == MAIN_ACTION` 时，`ACTION_STEP_TYPE` 进一步细分当前行动阶段的具体类型。客户端通过 `GameState.GetActionStepType()` 和 `GameState.IsActionStep()` 两个方法读取。

写入方未在客户端代码中，推测由服务端在回合阶段切换时设置。

## 代码引用

### GameState.cs — `GetActionStepType()`（行：966-968）

```csharp
public ACTION_STEP_TYPE GetActionStepType()
{
	return (ACTION_STEP_TYPE)this.m_gameEntity.GetTag(GAME_TAG.ACTION_STEP_TYPE);
}
```

读取当前 GameEntity 上的 ACTION_STEP_TYPE 值。

### GameState.cs — `IsActionStep()`（行：960-963）

```csharp
public bool IsActionStep()
{
	return this.m_gameEntity != null && this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.STEP) == TAG_STEP.MAIN_ACTION;
}
```

辅助方法——判断当前是否处于 MAIN_ACTION 阶段。LettuceMissionEntity 中的消费代码在读取 ACTION_STEP_TYPE 前先调用此方法确认阶段（消费端约定），但 GetActionStepType() 自身直接读 tag 不经过此方法。

### LettuceMissionEntity.cs — `AttemptAutoInput()`（行：329-338）

```csharp
ACTION_STEP_TYPE tag = GameState.Get().GetGameEntity().GetTag<ACTION_STEP_TYPE>(GAME_TAG.ACTION_STEP_TYPE);
if (tag == ACTION_STEP_TYPE.DEFAULT)
{
	this.AutoSelectNextPendingMercenary();
	return;
}
if (tag != ACTION_STEP_TYPE.LETTUCE_MERCENARY_SELECTION)
{
	return;
}
```

在 DEFAULT 子阶段，自动选择下一个待操作的佣兵。

### LettuceMissionEntity.cs — `OnGameplaySceneLoaded()`（行：462-471）

```csharp
ACTION_STEP_TYPE tag = base.GetTag<ACTION_STEP_TYPE>(GAME_TAG.ACTION_STEP_TYPE);
bool flag = GameState.Get().IsActionStep();
if (flag)
{
	if (tag != ACTION_STEP_TYPE.DEFAULT)
	{
		if (tag == ACTION_STEP_TYPE.LETTUCE_MERCENARY_SELECTION)
		{
			GameEntity.Coroutines.StartCoroutine(this.OnNominationPhase());
		}
```

游戏场景加载后，在 LETTUCE_MERCENARY_SELECTION 子阶段启动"提名阶段"协程（OnNominationPhase），引导玩家选择佣兵。

### LettuceMissionEntity.cs — `GetOverwriteKeywordHelpPanelDisplay()`（行：708）

```csharp
if (entity.IsControlledByFriendlySidePlayer() && GameState.Get().IsActionStep() && base.GetTag<ACTION_STEP_TYPE>(GAME_TAG.ACTION_STEP_TYPE) == ACTION_STEP_TYPE.LETTUCE_MERCENARY_SELECTION)
```

在佣兵选择子阶段，覆写关键词帮助面板的显示内容，展示佣兵的能力信息。

### LettuceMissionEntity.cs — `ShouldOverwriteEndTurnButtonNoMorePlaysState()`（行：886-897）

```csharp
if (GameState.Get().IsActionStep())
{
	ACTION_STEP_TYPE tag = base.GetTag<ACTION_STEP_TYPE>(GAME_TAG.ACTION_STEP_TYPE);
	if (tag != ACTION_STEP_TYPE.DEFAULT)
	{
		if (tag == ACTION_STEP_TYPE.LETTUCE_MERCENARY_SELECTION)
		{
			int nominatedMercenariesCount = this.GetNominatedMercenariesCount();
			int benchedMercenariesCount = this.GetBenchedMercenariesCount();
			int num = GameState.Get().GetLocalSidePlayer().GetTag(GAME_TAG.LETTUCE_MAX_IN_PLAY_MERCENARIES);
			num = Math.Min(benchedMercenariesCount + nominatedMercenariesCount, num);
			if (nominatedMercenariesCount >= num)
```

在佣兵选择子阶段，根据已提名佣兵数量覆写"结束回合"按钮的无更多操作状态。

### LettuceTutorialBossMissionEntity.cs — `OnLettuceMissionEntityReconnect()`（行：39-44）

```csharp
protected override void OnLettuceMissionEntityReconnect(int currentTurn)
{
	if (currentTurn == 1 && base.GetTag<ACTION_STEP_TYPE>(GAME_TAG.ACTION_STEP_TYPE) == ACTION_STEP_TYPE.DEFAULT && !base.IsAnyFriendlyAbilitySelected())
	{
		this.SetTutorialStep(LettuceTutorialBossMissionEntity.TutorialStep.MOUSEOVER_INSPECT);
	}
}
```

教程 Boss 关卡重连时，第 1 回合 DEFAULT 子阶段 + 未选技能 → 触发鼠标悬停检查教程步骤。

### LettuceTutorialBossMissionEntity.cs — `NotifyOfStartOfTurnEventsFinished()`（行：179-184）

```csharp
int tag = base.GetTag(GAME_TAG.TURN);
int tag2 = GameState.Get().GetGameEntity().GetTag(GAME_TAG.ACTION_STEP_TYPE);
if (tag == 1 && tag2 == 0)
{
	this.SetTutorialStep(LettuceTutorialBossMissionEntity.TutorialStep.MOUSEOVER_INSPECT);
}
```

回合开始事件完成后，第 1 回合 + ACTION_STEP_TYPE == DEFAULT(0) → 触发教程步骤。注意此处通过 GameEntity（而非自身）读取 tag 值，与 OnLettuceMissionEntityReconnect 中从自身读取不同。

### LettuceTutorialFourMissionEntity.cs — `OnLettuceMissionEntityReconnect()`（行：33-54）

```csharp
protected override void OnLettuceMissionEntityReconnect(int currentTurn)
{
	if (base.GetTag<ACTION_STEP_TYPE>(GAME_TAG.ACTION_STEP_TYPE) != ACTION_STEP_TYPE.LETTUCE_MERCENARY_SELECTION)
	{
		return;
	}
	if (currentTurn != 1)
	{
		if (currentTurn != 2)
		{
			return;
		}
		if (GameState.Get().GetFriendlySidePlayer().GetHandZone().GetCards().Count > 0)
		{
			this.SetTutorialStep(LettuceTutorialFourMissionEntity.TutorialStep.REPLACEMENT);
		}
	}
	else if (GameState.Get().GetFriendlySidePlayer().GetBattlefieldZone().GetCards().Count == 0)
	{
		this.SetTutorialStep(LettuceTutorialFourMissionEntity.TutorialStep.BENCH_TUTORIAL);
		return;
	}
}
```

教程第四关重连时，仅在 LETTUCE_MERCENARY_SELECTION 子阶段处理——第 1 回合场上无佣兵触发备战教程，第 2 回合手牌有卡触发替换教程。

### LettuceTutorialFourMissionEntity.cs — `NotifyOfStartOfTurnEventsFinished()`（行：58-68）

```csharp
public override void NotifyOfStartOfTurnEventsFinished()
{
	int tag = base.GetTag(GAME_TAG.TURN);
	int tag2 = GameState.Get().GetGameEntity().GetTag(GAME_TAG.ACTION_STEP_TYPE);
	if (tag == 1 && tag2 == 1)
	{
		this.SetTutorialStep(LettuceTutorialFourMissionEntity.TutorialStep.BENCH_TUTORIAL);
	}
	if (tag == 2 && tag2 == 1)
	{
		this.SetTutorialStep(LettuceTutorialFourMissionEntity.TutorialStep.REPLACEMENT);
	}
```

回合开始事件完成后，根据回合数和 ACTION_STEP_TYPE 触发不同教程步骤。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| STEP | 19 | ACTION_STEP_TYPE 仅在 STEP == MAIN_ACTION 时有意义 |
| LETTUCE_MAX_IN_PLAY_MERCENARIES | 1704 | 佣兵选择阶段结束后，判断是否允许结束回合时使用的出战数量上限 |
| TURN | 20 | 教程实体中组合 TURN + ACTION_STEP_TYPE 判断教程步骤 |

## 值语义

**类型**：枚举（ACTION_STEP_TYPE enum）

| 值 | 常量 | 含义 |
|----|------|------|
| 0 | DEFAULT | 普通行动阶段 |
| 1 | LETTUCE_MERCENARY_SELECTION | 佣兵选择子阶段 |
