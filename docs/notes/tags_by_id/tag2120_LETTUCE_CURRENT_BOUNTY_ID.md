# LETTUCE_CURRENT_BOUNTY_ID (2120)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

LETTUCE_CURRENT_BOUNTY_ID 存储当前佣兵任务（Bounty）的数据库 ID。客户端在佣兵模式任务开始时读取此 tag，用于查表判断当前任务是否为教程任务，从而决定是否允许视觉随机化（lighting changes）。

如果当前任务属于教程 BountySet，则禁用 MercenariesBoard 的视觉随机化效果。

写入方未在客户端代码中——推测此 tag 的值由服务端在进入佣兵任务时设置。

## 代码引用

### LettuceMissionEntity.cs — 任务开始逻辑 (行: 484)

```csharp
		MercenariesBoard mercenariesBoard = Board.Get() as MercenariesBoard;
		if (mercenariesBoard != null)
		{
			int tag2 = base.GetTag(GAME_TAG.GAME_SEED);
			bool isFinalBoss = GameUtils.IsFinalBossNodeType(base.GetTag(GAME_TAG.LETTUCE_NODE_TYPE));
			bool allowLightingChanges = true;
			int tag3 = base.GetTag(GAME_TAG.LETTUCE_CURRENT_BOUNTY_ID);
			LettuceBountyDbfRecord record = GameDbf.LettuceBounty.GetRecord(tag3);
			if (record != null && record.BountySetRecord != null && record.BountySetRecord.IsTutorial)
			{
				allowLightingChanges = false;
			}
			mercenariesBoard.RandomizeVisuals(isFinalBoss, allowLightingChanges, tag2);
		}
```

唯一消费点。读取 tag 值作为 LettuceBounty 数据库记录的查找键。如果查到的 Bounty 属于教程 BountySet（`IsTutorial == true`），则禁止 MercenariesBoard 的视觉随机化效果。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_NODE_TYPE | 2042 | 同一代码块中读取——用于判断是否为最终 Boss 节点 |
| GAME_SEED | 1078 | 同一代码块中读取——作为 RandomizeVisuals 的种子参数 |
| LETTUCE_OVERTIME | 2123 | 同文件（LettuceMissionEntity.cs）中使用——同属佣兵模式任务相关 tag |

## 值语义

**类型**：数值（int）——数据库外键

| 值 | 含义 |
|----|------|
| 0 或未设置 | 无当前任务 |
| 正整数 | LettuceBounty 数据库记录 ID——用于查表获取任务配置（BountySet、是否教程等） |

值由服务端写入。推测在佣兵任务开始时设置，任务结束或退出时由服务端清除（客户端仅展示读取侧，写入时机未确认）。
