# LETTUCE_OVERTIME (2123)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

从名称推断，LETTUCE_OVERTIME 标记佣兵模式任务已进入加时阶段。在准备阶段（Preparation Phase），客户端通过此 tag 决定显示哪个视觉提示弹窗：正常准备阶段显示 "Prep" 弹窗，加时阶段显示 "Fatigue" 弹窗。客户端代码中此 tag 仅此一处消费点。

从名称推断，加时阶段可能类似疲劳机制——任务回合数超出正常上限后的惩罚阶段。写入方未在客户端代码中——此 tag 由服务端在任务进入加时时设置。

## 代码引用

### LettuceMissionEntity.cs — `OnPreparationPhase()` 协程 (行: 1007)

```csharp
	private IEnumerator OnPreparationPhase()
	{
		EndTurnButton.Get().UpdateButtonText();
		global::TurnTimer.Get().OnMercenariesPhaseChange();
		ZoneMgr.Get().ClearLocalChangeListHistory();
		this.ShiftPlayZoneForGamePhase(2);
		string playmakerState;
		if (base.HasTag(GAME_TAG.LETTUCE_OVERTIME))
		{
			playmakerState = "Fatigue";
		}
		else
		{
			playmakerState = "Prep";
		}
		this.ShowPopup(playmakerState);
		this.SetFullScreenFXForPreparation();
```

唯一消费点。在准备阶段协程中，根据 LETTUCE_OVERTIME 是否存在来选择 playmaker 状态字符串——有加时标记时显示 "Fatigue"（疲劳弹窗），否则显示 "Prep"（正常准备弹窗）。选定的状态字符串传给 `ShowPopup()` 驱动 UI 展示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_CURRENT_BOUNTY_ID | 2120 | 同文件（LettuceMissionEntity.cs）中使用——同属佣兵模式任务相关 tag，在任务开始阶段协同读取 |
| TURN | 20 | 代码中邻近读取——用于判断对局是否已开始 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常准备阶段——显示 "Prep" 弹窗 |
| 非零 (1) | 加时（疲劳）阶段——显示 "Fatigue" 弹窗 |

写入由服务端控制。推测在佣兵任务进入加时阶段时由服务端设置，任务结束后清除（客户端仅展示读取侧，写入时机未确认）。
