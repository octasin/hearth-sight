# MISSION_EVENT (6)

## 机制

MISSION_EVENT 是一个运行时数值 tag，用于服务端/引擎向客户端传递"任务事件"——在冒险模式、地牢模式、BOTA 谜题中驱动脚本逻辑。它不附着在特定卡牌上，而是直接设置在 GameEntity 上。

当 MISSION_EVENT 的值发生变化时，客户端通过两条路径处理事件：

1. **MissionEntity.OnTagChanged** — 检测到 tag 变化后调用 `HandleMissionEvent(newValue)`，启动协程 `HandleMissionEventWithTiming(missionEvent)`。这是各冒险 boss 子类重写的核心方法，在其内部根据不同的 missionEvent 值触发对应的脚本行为（播放语音、更新 UI、控制视觉效果、记录进度等）。

2. **GameEntity.OnRealTimeTagChanged** — 实时 tag 变化通道，调用 `HandleRealTimeMissionEvent(change.Value)`。GameEntity 中该方法为空 virtual，由特定子类（如 TB_BaconShop）重写以处理需要即时响应的少量事件。

此外，服务端也可以通过 `SendCustomEvent(eventID)` 直接触发 `HandleMissionEvent(eventID)`，绕过 tag 变更系统。

客户端处理完事件后，通常会将 tag 值重置为 0（`SetTag(GAME_TAG.MISSION_EVENT, 0)`），作为已处理的确认信号。这形成了"服务端设值 -> 客户端处理 -> 客户端归零"的握手模式。

### 值的来源

- **服务端 / power 脚本** 在运行时设置 MISSION_EVENT 的值，通过 HistTagChange 网络包推送到客户端
- **客户端自身** 在事件处理完成后将值重置为 0
- **非 dbf 静态数据**：在 `CARD_TAG.json` 中搜索 `"m_tagId": 6` 无匹配——它不是卡牌属性，而是对局实体（GameEntity）上的运行时状态

### 生命周期

- **初始值**：对局开始时默认为 0
- **写入时机**：服务端在特定游戏事件发生时写入事件 ID（如玩家到达特定回合、特定随从死亡、谜题进度更新等）
- **读取时机**：
  - 每次 tag 值变化时（OnTagChanged / OnRealTimeTagChanged）
  - 换牌初始化时（NotifyOfMulliganInitialized — 部分冒险如 ICC_03_SECRETS、LOE03_AncientTemple 会读取当前值恢复 UI 状态）
  - 断线重连时（如 TB_BaconShop_Tutorial 在 OnReconnect 中读取当前值重新触发事件）
  - 谜题开始时（BOTA 各 Puzzle 在 RespondToPuzzleStartWithTiming 中读取当前值判断玩家进度）
- **会变化**：一局中可多次变化，每次服务端推送新事件 ID 就触发一次处理流程
- **不会被覆盖**（除归零外）：客户端只在处理完事件后将值重置为 0，不会随意写入其他值。BOTA_MissionEntity 中有一例外：先设 77 再设 0，用两个连续变化触发 puzzle return line 的播放

## 代码引用

### MissionEntity.cs — `OnTagChanged()`（行：52-84）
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
		else if (change.newValue == 4)
		{
			this.HandleMulliganTagChange();
		}
		else if (change.newValue == 10 && (change.oldValue == 9 || change.oldValue == 19) && !GameState.Get().IsFriendlySidePlayerTurn())
		{
			this.HandleStartOfTurn(base.GetTag(GAME_TAG.TURN));
		}
	}
	else
	{
		this.HandleMissionEvent(change.newValue);
	}
	base.OnTagChanged(change);
}
```
MissionEntity 的 tag 变化处理入口。MISSION_EVENT 被单独分流到 `HandleMissionEvent()`，其他 tag（STEP、NEXT_STEP）走各自的处理逻辑。注意入口第一行 `if (tag != GAME_TAG.MISSION_EVENT)` 表示非 MISSION_EVENT 的 tag 进入步步递进的分支树，而 MISSION_EVENT 本身直接进入 `else` 分支。

### MissionEntity.cs — `HandleMissionEvent()` / `HandleVoThenMissionEventWithTiming()` / `HandleMissionEventWithTiming()`（行：387-407）
```csharp
protected void HandleMissionEvent(int missionEvent)
{
	GameEntity.Coroutines.StartCoroutine(this.HandleVoThenMissionEventWithTiming(missionEvent));
}

protected IEnumerator HandleVoThenMissionEventWithTiming(int missionEvent)
{
	if (this.m_voHandler != null)
	{
		yield return this.m_voHandler.HandleMissionEventWithTiming(missionEvent);
	}
	yield return this.HandleMissionEventWithTiming(missionEvent);
	yield break;
}

protected virtual IEnumerator HandleMissionEventWithTiming(int missionEvent)
{
	yield break;
}
```
事件处理流程：先让 VO handler 处理语音事件（1000+ 范围的 VO 播放控制），再调用子类重写的 `HandleMissionEventWithTiming()`。基类该方法为空（yield break），子类在此实现各冒险的特定逻辑。

### MissionEntity.cs — `SendCustomEvent()`（行：94-97）
```csharp
public override void SendCustomEvent(int eventID)
{
	this.HandleMissionEvent(eventID);
}
```
服务端可直接通过 `SendCustomEvent` 触发 mission event 处理，无需经过 tag 变更——这是绕过 tag 系统的直接通道。Cheats.cs 中也有调用：`GameState.Get().GetGameEntity().SendCustomEvent(num)`（行 2165），用于开发调试。

### GameEntity.cs — `OnRealTimeTagChanged()`（行：642-657）
```csharp
public override void OnRealTimeTagChanged(Network.HistTagChange change)
{
	GAME_TAG tag = (GAME_TAG)change.Tag;
	if (tag <= GAME_TAG.STEP)
	{
		if (tag == GAME_TAG.MISSION_EVENT)
		{
			this.HandleRealTimeMissionEvent(change.Value);
			return;
		}
		if (tag != GAME_TAG.STEP)
		{
			return;
		}
		this.SetRealTimeStep(change.Value);
		return;
	}
	else
	{
		if (tag == GAME_TAG.TURN)
```
GameEntity 中的实时 tag 变化处理：MISSION_EVENT 被分流到 `HandleRealTimeMissionEvent()`（基类为空 virtual）。注意实时通道和普通 OnTagChanged 是两条独立路径——实时通道用于不需要等待动画/VO 的即时响应。

### GameEntity.cs — `HandleRealTimeMissionEvent()`（行：1315-1317）
```csharp
public virtual void HandleRealTimeMissionEvent(int missionEvent)
{
}
```
基类空实现。子类可重写以响应特定 mission event。TB_BaconShop 重写此方法来处理战棋中的 mission event（如值 2 关闭通知表情）。

### VoPlaybackHandler.cs — `HandleMissionEventWithTiming()`（行：100-212）
```csharp
public virtual IEnumerator HandleMissionEventWithTiming(int missionEvent)
{
	while (this.m_enemySpeaking)
	{
		yield return null;
	}
	if (missionEvent == 911)
	{
		GameState.Get().SetBusy(true);
		while (this.m_enemySpeaking) { yield return null; }
		GameState.Get().SetBusy(false);
		yield break;
	}
	Actor actor = this.FindRandomEnemyActorInPlay();
	Actor enemyActor = this.FindRandomFriendlyActorInPlay();
	GameEntity gameEntity = GameState.Get().GetGameEntity();
	gameEntity.GetTag(GAME_TAG.TURN);
	gameEntity.GetTag(GAME_TAG.EXTRA_TURNS_TAKEN_THIS_GAME);
	if (missionEvent != 602)
	{
		if (missionEvent != 603)
		{
			switch (missionEvent)
			{
			case 1000:
				GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				if (this.m_PlayPlayerVOLineIndex + 1 >= this.m_PlayerVOLines.Count)
					this.m_PlayPlayerVOLineIndex = 0;
				else this.m_PlayPlayerVOLineIndex++;
				yield return this.MissionPlayVO(actor, this.m_PlayerVOLines[this.m_PlayPlayerVOLineIndex]);
				break;
			case 1001:
				GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				yield return this.MissionPlayVO(actor, this.m_PlayerVOLines[this.m_PlayPlayerVOLineIndex]);
				break;
			case 1002:
				GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				if (this.m_PlayBossVOLineIndex + 1 >= this.m_BossVOLines.Count)
					this.m_PlayBossVOLineIndex = 0;
				else this.m_PlayBossVOLineIndex++;
				yield return this.MissionPlayVO(enemyActor, this.m_BossVOLines[this.m_PlayBossVOLineIndex]);
				break;
			case 1003:
				GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				yield return this.MissionPlayVO(enemyActor, this.m_BossVOLines[this.m_PlayBossVOLineIndex]);
				break;
			case 1010: /* toggle m_forceAlwaysPlayLine */ break;
			case 1011: GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				/* play all boss + player VO lines */ break;
			case 1012: GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				/* play all boss VO lines */ break;
			case 1013: GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				/* play all player VO lines */ break;
			}
		}
		else { this.m_MissionDisableAutomaticVO = false; }
	}
```
VO 播放控制层。事件值 1000-1013 控制玩家/boss 语音的播放进度和重置，每次播放后都将 MISSION_EVENT 置 0 表示已消费。602 禁用自动 VO，603 恢复自动 VO。911 用于等待当前语音结束（busy signal）。此方法在 `HandleVoThenMissionEventWithTiming` 中被优先调用，早于具体冒险子类的处理逻辑。

### BOTA_MissionEntity.cs — `DoGameSpecificPostIntroActions()`（行：292-307）
```csharp
Actor actor = GameState.Get().GetOpposingSidePlayer().GetHeroCard().GetActor();
if (currentPuzzleProgress == 1)
{
	Gameplay.Get().StartCoroutine(base.PlayBossLine(actor, BOTA_MissionEntity.s_introLine, 2.5f));
}
else if (this.s_returnLineOverride)
{
	GameEntity gameEntity = GameState.Get().GetGameEntity();
	gameEntity.SetTag(GAME_TAG.MISSION_EVENT, 77);
	gameEntity.SetTag(GAME_TAG.MISSION_EVENT, 0);
}
else
{
	Gameplay.Get().StartCoroutine(base.PlayBossLine(actor, BOTA_MissionEntity.s_returnLine, 2.5f));
}
```
BOTA 谜题中客户端主动写入 MISSION_EVENT 的稀有案例。当 `s_returnLineOverride` 为 true 时，连续设置 77 和 0 来触发 puzzle return line 的播放——每次 SetTag 变化都通过实时 tag 变化通道触发事件链。

### BOTA_Lethal_Puzzle_1.cs — `RespondToPuzzleStartWithTiming()`（行：116-137）
```csharp
protected override IEnumerator RespondToPuzzleStartWithTiming()
{
	GameEntity gameEntity = GameState.Get().GetGameEntity();
	int currentMissionEvent = gameEntity.GetTag(GAME_TAG.MISSION_EVENT);
	if (currentMissionEvent == 10)
		yield return base.PlayBigCharacterQuoteAndWait("MyraRotspring_BrassRing_Quote.prefab:...", BOTA_Lethal_Puzzle_1.VO_BOTA_BOSS_14h_Female_Undead_Tutorial_01, ...);
	if (currentMissionEvent == 20)
		yield return base.PlayBigCharacterQuoteAndWait("MyraRotspring_BrassRing_Quote.prefab:...", BOTA_Lethal_Puzzle_1.VO_BOTA_BOSS_14h_Female_Undead_Tutorial_04, ...);
	if (currentMissionEvent == 40)
		yield return base.PlayBigCharacterQuoteAndWait("MyraRotspring_BrassRing_Quote.prefab:...", BOTA_Lethal_Puzzle_1.VO_BOTA_BOSS_14h_Female_Undead_Tutorial_05, ...);
	if (currentMissionEvent == 70)
		yield return base.PlayBigCharacterQuoteAndWait("MyraRotspring_BrassRing_Quote.prefab:...", BOTA_Lethal_Puzzle_1.VO_BOTA_BOSS_14h_Female_Undead_Tutorial_06, ...);
	yield break;
}
```
BOTA 致命谜题在进入时读取当前 MISSION_EVENT 值来判断玩家已破解的谜题进度，据此播放对应的教程语音。值 10/20/40/70 对应不同的进度里程碑。同样的模式也出现在 BOTA_Clear_Puzzle_1.cs（值 10/20/50/80，行 93-113）和 BOTA_Survival_Puzzle_1.cs（值 10/20/30/40，行 90-109）中。

### BOM_02_Xyrella_Dungeon.cs — `HandleMissionEventWithTiming()`（行：126-307）
```csharp
protected override IEnumerator HandleMissionEventWithTiming(int missionEvent)
{
	while (this.m_enemySpeaking) { yield return null; }
	if (missionEvent == 911) { /* busy wait */ yield break; }
	// ... actor setup ...
	if (missionEvent <= 518)
	{
		if (missionEvent == 516) { /* death line */ }
		else if (missionEvent == 518) { /* banter VO with companion death checks */ }
	}
	else switch (missionEvent)
	{
		case 600: this.m_Mission_EnemyHeroShouldExplodeOnDefeat = false; break;
		case 601: this.m_Mission_FriendlyHeroShouldExplodeOnDefeat = false; break;
		case 602: this.m_MissionDisableAutomaticVO = true; break;
		case 603: this.m_MissionDisableAutomaticVO = false; break;
		case 610: this.m_Mission_EnemyHeroShouldExplodeOnDefeat = true; break;
		case 611: this.m_Mission_FriendlyHeroShouldExplodeOnDefeat = true; break;
		case 612: this.m_DoEmoteDrivenStart = true; break;
		default:
			switch (missionEvent)
			{
			case 1000: GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				/* play next player VO */ break;
			case 1001: GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				/* play current player VO */ break;
			case 1002: GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				/* play next boss VO */ break;
			case 1003: GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				/* play current boss VO */ break;
			case 1010: /* toggle forceAlwaysPlayLine */ break;
			case 1011: GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				/* play all boss + player VO */ break;
			case 1012: GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				/* play all boss VO */ break;
			case 1013: GameState.Get().GetGameEntity().SetTag(GAME_TAG.MISSION_EVENT, 0);
				/* play all player VO */ break;
			}
	}
}
```
典型的 BOM 地牢事件处理。展示 MISSION_EVENT 值的完整分层：低段值（500+）用于剧情事件和死亡台词；中段值（600-612）用于开关游戏行为标志（爆炸效果、自动 VO、表情驱动开局）；高段值（1000+）是 VO 播放控制，处理后立即归零。

### ICC_03_SECRETS.cs — `NotifyOfMulliganInitialized()`（行：60-65）和 `CustomChoiceBannerText()`（行：85-116）
```csharp
// NotifyOfMulliganInitialized (line 60-65):
public override void NotifyOfMulliganInitialized()
{
	base.NotifyOfMulliganInitialized();
	this.m_mostRecentMissionEvent = base.GetTag(GAME_TAG.MISSION_EVENT);
	this.InitVisuals();
}

// CustomChoiceBannerText (line 85-116):
public override string CustomChoiceBannerText()
{
	if (base.GetTag<TAG_STEP>(GAME_TAG.STEP) == TAG_STEP.MAIN_START)
	{
		string text = null;
		int mostRecentMissionEvent = this.m_mostRecentMissionEvent;
		if (mostRecentMissionEvent != 4)
		{
			switch (mostRecentMissionEvent)
			{
			case 10: text = "MISSION_GLOWING_POOL"; break;
			case 11: text = "MISSION_PIT_OF_SPIKES"; break;
			case 12: text = "MISSION_TAKE_THE_SHORTCUT"; break;
			}
		}
		else { text = "MISSION_STATUES_EYE"; }
		if (text != null) return GameStrings.Get(text);
	}
	return null;
}
```
冰封王座第三关在换牌初始化时读取当前 MISSION_EVENT 值缓存到 `m_mostRecentMissionEvent`。在 MAIN_START 阶段的 choice banner 中根据该值显示不同任务提示文本（值 4="MISSION_STATUES_EYE"，值 10="MISSION_GLOWING_POOL" 等）。

### LOE03_AncientTemple.cs — `NotifyOfMulliganInitialized()`（行：60-65）和 `HandleMissionEventWithTiming()`（行：119-208）
```csharp
// NotifyOfMulliganInitialized (line 60-65):
public override void NotifyOfMulliganInitialized()
{
	base.NotifyOfMulliganInitialized();
	this.m_mostRecentMissionEvent = base.GetTag(GAME_TAG.MISSION_EVENT);
	this.InitVisuals();
}

// HandleMissionEventWithTiming (line 119-121, with switch cases 1-10):
protected override IEnumerator HandleMissionEventWithTiming(int missionEvent)
{
	this.m_mostRecentMissionEvent = missionEvent;
	yield return Gameplay.Get().StartCoroutine(base.HandleMissionEventWithTiming(missionEvent));
	switch (missionEvent)
	{
	case 1: /* "VO_LOE_03_TURN_5_4" */ break;
	case 2: /* "VO_LOE_03_TURN_6" */ break;
	case 3: /* "VO_LOE_03_TURN_9" */ break;
	case 4: /* "VO_LOE_03_TURN_5" */ break;
	case 5: /* "VO_LOE_03_TURN_4_GOOD" */ break;
	case 6: /* "VO_LOE_03_TURN_4_BAD" */ break;
	case 7: /* "VO_LOE_03_TURN_6_2" */ break;
	case 8: /* "VO_LOE_03_TURN_4_NEITHER" */ break;
	case 9: /* "VO_LOE_03_TURN_3_WARNING" */ break;
	case 10: /* "VO_LOE_03_TURN_2" + "VO_LOE_03_TURN_2_2" */ break;
	}
}
```
探险者协会第三关（古老神庙）：每次收到新 MISSION_EVENT 时更新 `m_mostRecentMissionEvent` 缓存并触发对应的剧情语音。值 1-10 分别对应不同回合/进度的语音台词。同 ICC_03 一样，利用 `m_mostRecentMissionEvent` 在重连或换牌时恢复 UI 状态。

### TB_BaconShop.cs — `HandleRealTimeMissionEvent()`（行：1567-1573）
```csharp
public override void HandleRealTimeMissionEvent(int missionEvent)
{
	if (missionEvent == 2)
	{
		this.SetGameNotificationEmotesEnabled(false);
	}
}
```
酒馆战棋使用实时通道处理 MISSION_EVENT。值 2 用于关闭游戏内通知表情。通过重写 `HandleRealTimeMissionEvent` 而非 `HandleMissionEventWithTiming` 实现即时响应。

### TB_BaconShop_Tutorial.cs — `OnReconnect()`（行：172-195）
```csharp
protected IEnumerator OnReconnect()
{
	if (GameState.Get().GetGameEntity().GetTag(GAME_TAG.TURN) <= 12)
	{
		this.SetInputEnableForAllButtons(false);
		this.SetInputEnableForAllCards(false);
	}
	this.HideShopTutorials();
	yield return new WaitForSeconds(3f);
	int tag = GameState.Get().GetGameEntity().GetTag(GAME_TAG.MISSION_EVENT);
	if (GameMgr.Get().IsSpectator())
	{
		if (tag == 1 || tag == 2 || tag == 5)
			GameEntity.Coroutines.StartCoroutine(this.HandleMissionEventWithTiming(tag));
	}
	else
	{
		GameEntity.Coroutines.StartCoroutine(this.HandleMissionEventWithTiming(tag));
	}
	yield break;
}
```
酒馆战棋教程在断线重连时读取当前 MISSION_EVENT 值并重新触发事件处理。非观战模式下无条件重播当前事件；观战模式下仅在特定值 1/2/5 时才触发，避免干扰观众体验。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| STEP | 19 | MissionEntity.OnTagChanged 中与 MISSION_EVENT 并列分流处理；冒险事件处理中常结合 STEP 判断当前游戏阶段 |
| NEXT_STEP | 198 | 同 STEP，在 OnTagChanged 中平行处理 |
| TURN | 20 | 事件处理方法中经常读取当前回合数以决定行为（如 LOE03 根据回合播不同语音、TB_BaconShop_Tutorial 检查 turn <= 12） |
| EXTRA_TURNS_TAKEN_THIS_GAME | 548 | VoPlaybackHandler 和 BOM 地牢在处理 MISSION_EVENT 前读取此 tag 判断额外回合状态 |
| PUZZLE_MODE | 1073 | BOTA 谜题中与 MISSION_EVENT 共同使用——MISSION_EVENT 传递进度值，PUZZLE_MODE 标识谜题模式 |
| PUZZLE_COMPLETED | 984 | BOTA 谜题中 MISSION_EVENT=99 表示单题完成，PUZZLE_COMPLETED 标记整体谜题通关状态 |

## 值语义

**类型**：数值（int，事件 ID）

值的具体含义由每个冒险子类的 `HandleMissionEventWithTiming` / `HandleRealTimeMissionEvent` 定义，不同冒险的值空间独立。以下是跨文件观察到的通用值范围：

| 值范围 | 含义 |
|--------|------|
| 0 | 默认值 / 已消费确认（客户端处理完事件后重置为此值） |
| 1-99 | 冒险特定剧情事件。具体含义因冒险而异：LOE03 用 1-10 控制回合语音和 choice banner 文本；ICC_03 用 4/10/11/12 控制 choice banner 文本；BOTA 用 10/20/30/40/50/70/80 标记谜题进度、99 标记单题完成 |
| 77 | BOTA 专用：puzzle return line 触发信号（BOTA_MissionEntity 客户端自行设置，非服务端推送） |
| 500-518 | BOM/BoH 地牢剧情事件（如 514 mulligan 前事件、516 死亡台词、518 banter VO） |
| 600-612 | BOM/BoH 地牢游戏行为开关：600/610 控制敌方英雄爆炸效果、601/611 控制己方英雄爆炸效果、602/603 控制自动 VO 开关、612 表情驱动开局 |
| 911 | 等待信号：使处理协程等待当前语音播放完毕（busy loop，等待 m_enemySpeaking 变为 false） |
| 1000-1013 | VO 播放控制协议。1000 播放下一句玩家语音、1001 播放当前玩家语音、1002 播放下一句 boss 语音、1003 播放当前 boss 语音、1010 切换强制播放标志、1011 批量播放全部语音（boss+玩家）、1012 批量播放全部 boss 语音、1013 批量播放全部玩家语音。所有值（除 1010）处理完都会将 MISSION_EVENT 重置为 0 |
