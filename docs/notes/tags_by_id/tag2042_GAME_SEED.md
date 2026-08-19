# GAME_SEED (2042)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> **🔵 客户端可验证**（GetTag 存在）
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

此 tag 是一个随机种子值，用于驱动佣兵（Mercenaries）模式中战斗场地的视觉效果随机化。

客户端的唯一消费方在 `LettuceMissionEntity` 中：在准备阶段开始后，读取此 tag 的值（`int seed = GetTag(GAME_TAG.GAME_SEED)`），传递给佣兵棋盘（`MercenariesBoard.RandomizeVisuals(isFinalBoss, allowLightingChanges, seed)`），用于生成该场对局的随机棋盘视觉效果（如光照、环境装饰等）。

此 tag 无 dbf 记录，是纯运行时 tag。写入方未在客户端代码中——推测由服务端在对局开始时生成并下发给客户端。

## 代码引用

### LettuceMissionEntity.cs — 准备阶段（行：478-491）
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
读取 `GAME_SEED` 作为随机种子传给 `MercenariesBoard.RandomizeVisuals()`。教程模式禁用光照变化（`allowLightingChanges = false`）。

### GAME_TAG.cs — 枚举定义（行：73）
```csharp
	GAME_SEED = 2042,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_NODE_TYPE | 2347 | 同文件消费——决定是否为最终 Boss 节点，影响棋盘视觉强度 |
| LETTUCE_CURRENT_BOUNTY_ID | 2376 | 同文件消费——决定是否为教程，影响是否允许光照变化 |

## 值语义

**类型**：数值（随机种子）

种子值用于 `RandomizeVisuals()` 的随机数生成器初始化。相同种子产生相同的视觉布局。具体的值由服务端在对局开始时生成，客户端仅读取使用。
