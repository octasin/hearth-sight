# LETTUCE_SHOW_OPPOSING_FAKE_HAND (2224)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

LETTUCE_SHOW_OPPOSING_FAKE_HAND 是一个布尔标记，控制佣兵模式中是否显示对手的"假手牌"（Fake Hand）。在任务实体初始化时（TURN > 0 且非默认 Action Step），客户端检查此 tag——如果存在，调用 `ShowOpposingFakeHand()` 展示对手的模拟手牌。

从名称推断，此功能可能用于教程或特殊任务场景——向玩家展示"对手有卡牌在手中"的视觉提示，即使对手实际上没有真实的手牌实体。

写入方未在客户端代码中——推测此 tag 的值由服务端在特定任务配置中设置。

## 代码引用

### LettuceMissionEntity.cs — 任务初始化 (行: 499)

```csharp
	if (tag4 > 0)
	{
		if (flag && tag == ACTION_STEP_TYPE.DEFAULT)
		{
			this.UpdateAllMercenaryAbilityOrderBubbleText(false);
		}
		if (base.HasTag(GAME_TAG.LETTUCE_SHOW_OPPOSING_FAKE_HAND))
		{
			this.ShowOpposingFakeHand();
		}
		this.OnLettuceMissionEntityReconnect(tag4);
	}
```

唯一消费点。在任务实体初始化期间（TURN tag > 0 表示对局已开始），检查此 tag 并在存在时调用 `ShowOpposingFakeHand()`。此调用在重连处理（`OnLettuceMissionEntityReconnect`）之前执行。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TURN | 20 | 同一代码块中读取——控制初始化逻辑的触发时机（TURN > 0） |
| ACTION_STEP_TYPE | 1700 | 同一代码块中读取——控制 `UpdateAllMercenaryAbilityOrderBubbleText` 的触发 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 正常模式——不显示对手假手牌 |
| 非零 (1) | 显示对手假手牌——调用 ShowOpposingFakeHand() |

写入由服务端控制。推测在特定佣兵任务（如教程）中由服务端设置。
