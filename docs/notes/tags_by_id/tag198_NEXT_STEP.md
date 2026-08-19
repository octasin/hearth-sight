# NEXT_STEP (198)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 4 files, 5 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

NEXT_STEP 是 game entity 上的一个枚举 tag，值类型为 TAG_STEP。它表示**即将到来的游戏阶段**——当前 step 仍未结束，但服务端已经设定好了下一步的 step 值，客户端据此提前准备阶段切换逻辑。

该 tag 的写入由服务端控制，客户端代码中未发现 SetTag 调用。客户端通过 GetTag 和 OnTagChanged 两种方式读取：GetTag 用于同步查询"下一步是不是 X"，OnTagChanged 用于在 NEXT_STEP 变更时触发对应阶段的初始化逻辑。

### 值的来源

服务端在推动游戏进程时写入。客户端代码中无写入方。

### 生命周期

推测对局过程中随游戏阶段推进而多次变更。每次变更触发新的阶段初始化。从名称推断，其变化序列对应 TAG_STEP 枚举的自然推进顺序（INVALID → BEGIN_FIRST → BEGIN_SHUFFLE → BEGIN_DRAW → BEGIN_MULLIGAN → MAIN_BEGIN → MAIN_READY → ... → MAIN_ACTION → ...），但客户端代码未直接展示 NEXT_STEP 与 STEP 之间的时序关系。

## 代码引用

### GameState.cs — `IsMulliganPhasePending()`（行：1002-1031）

```csharp
public bool IsMulliganPhasePending()
{
	if (this.m_gameEntity == null)
	{
		return false;
	}
	if (this.m_gameEntity.GetTag<TAG_STEP>(GAME_TAG.NEXT_STEP) == TAG_STEP.BEGIN_MULLIGAN)
	{
		return true;
	}
	bool foundMulliganStep = false;
	int gameEntityId = this.m_gameEntity.GetEntityId();
	this.m_powerProcessor.ForEachTaskList(delegate(int queueIndex, PowerTaskList taskList)
	{
		List<PowerTask> taskList2 = taskList.GetTaskList();
		for (int i = 0; i < taskList2.Count; i++)
		{
			Network.HistTagChange histTagChange = taskList2[i].GetPower() as Network.HistTagChange;
			if (histTagChange != null && histTagChange.Entity == gameEntityId)
			{
				GAME_TAG tag = (GAME_TAG)histTagChange.Tag;
				if ((tag == GAME_TAG.STEP || tag == GAME_TAG.NEXT_STEP) && histTagChange.Value == 4)
				{
					foundMulliganStep = true;
					return;
				}
			}
		}
	});
	return foundMulliganStep;
}
```

**消费方式**：GetTag 同步读取 + power history 扫描。先直接读取当前 NEXT_STEP 是否为 BEGIN_MULLIGAN（值 4）；如果已经是，立即返回 true。否则遍历待处理的 power task，查找即将执行的 STEP 或 NEXT_STEP 变更为 4 的操作——即判断 mulligan 阶段是否"即将到来"。

### MissionEntity.cs — `OnTagChanged()`（行：52-68）

```csharp
public override void OnTagChanged(TagDelta change)
{
	GAME_TAG tag = (GAME_TAG)change.tag;
	if (tag != GAME_TAG.MISSION_EVENT)
	{
		if (tag != GAME_TAG.STEP)
		{
			if (tag == GAME_TAG.NEXT_STEP)
			{
				if (change.newValue == 6)
				{
					this.HandleMainReadyStep();
				}
				else if (change.newValue == 10 && (change.oldValue == 9 || change.oldValue == 19) && GameState.Get().IsLocalSidePlayerTurn())
				{
					TurnStartManager.Get().BeginPlayingTurnEvents();
				}
			}
		}
	}
}
```

**消费方式**：OnTagChanged 响应。NEXT_STEP 变为 MAIN_READY（值 6）时调用 HandleMainReadyStep()——冒险模式的"准备就绪"阶段处理。变为 MAIN_ACTION（值 10）且旧值为 MAIN_START（值 9）或 MAIN_PRE_ACTION（值 19）时，若当前是本地玩家回合则触发 BeginPlayingTurnEvents()。

### StandardGameEntity.cs — `OnTagChanged()`（行：7-30）

```csharp
public override void OnTagChanged(TagDelta change)
{
	GAME_TAG tag = (GAME_TAG)change.tag;
	if (tag != GAME_TAG.STEP)
	{
		if (tag == GAME_TAG.NEXT_STEP)
		{
			if (change.newValue == 6)
			{
				if (GameState.Get().IsMulliganManagerActive())
				{
					GameState.Get().SetMulliganBusy(true);
				}
			}
			else if (change.newValue == 10 && (change.oldValue == 9 || change.oldValue == 19))
			{
				GameState.Get().GetTimeTracker().ResetAccruedLostTime();
				if (GameState.Get().IsLocalSidePlayerTurn())
				{
					TurnStartManager.Get().BeginPlayingTurnEvents();
				}
			}
		}
	}
}
```

**消费方式**：OnTagChanged 响应，与 MissionEntity 类似但为标准对局模式。NEXT_STEP 变为 MAIN_READY（值 6）时设置 mulligan 忙碌状态。变为 MAIN_ACTION（值 10）时重置累积丢失时间并触发回合开始事件。

### Tags.cs — tag 字符串映射（行：44）

```csharp
case GAME_TAG.NEXT_STEP:
	goto IL_DC;
```

**消费方式**：在 tag ID 到字符串名称的 switch 映射表中，NEXT_STEP 被路由到对应的字符串处理逻辑（用于调试/日志输出 tag 名称）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| STEP | 19 | 同为 game entity 上的 TAG_STEP 枚举 tag。STEP 是当前阶段，NEXT_STEP 是即将到来的下一个阶段。在 GameState.IsMulliganPhasePending() 的 power history 扫描中两者被并列检查 |

## 值语义

**类型**：枚举（TAG_STEP）

代码中观测到的 TAG_STEP 值。其中 4 的映射来自代码中直接使用的 `TAG_STEP.BEGIN_MULLIGAN`；6 的映射由方法名 `HandleMainReadyStep()` 佐证；其余值（9/10/19）的映射来自 TAG_STEP.cs 枚举定义（按声明顺序）：

| 值 | TAG_STEP | 代码行为 |
|----|----------|---------|
| 4 | BEGIN_MULLIGAN | 代码中直接使用 `TAG_STEP.BEGIN_MULLIGAN`。IsMulliganPhasePending() 返回 true——mulligan 阶段即将开始 |
| 6 | MAIN_READY | 方法名 `HandleMainReadyStep()` 佐证。标准模式：SetMulliganBusy(true)；冒险模式：HandleMainReadyStep() |
| 9 | MAIN_START | 作为 oldValue 出现，是 MAIN_ACTION 的常见前序状态 |
| 10 | MAIN_ACTION | 回合行动阶段即将开始，触发 BeginPlayingTurnEvents()；标准模式额外重置累积丢失时间 |
| 19 | MAIN_PRE_ACTION | 作为 oldValue 出现，是 MAIN_ACTION 的另一种前序状态 |

完整的 TAG_STEP 枚举定义见 `TAG_STEP.cs`（INVALID=0 到 MAIN_POST_ACTION=20）。NEXT_STEP 推测可取任意 TAG_STEP 值，但客户端代码仅对上述几个值有特殊处理逻辑；其余值由默认阶段流转机制处理。

dbf 无记录——纯运行时 tag。
