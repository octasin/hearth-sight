# QUESTLINE_FINAL_REWARD_DATABASE_ID (1992)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> **🔵 客户端可验证**（GetTag 存在）
> `_query_dbf_tag.py` → 11 records (CARD_TAG.json) | `_query_card_tag.py` → 11 cards

## 机制

此 tag 存储任务线最终奖励卡的数据库 ID（database ID）。从名称和代码上下文推断：每个任务线卡牌的 dbf 配置中，将其最终奖励卡（完成任务线全部 3 个阶段后获得的传说随从/法术/英雄卡）的 Card DBID 记录在此 tag 中。

客户端代码中已知的消费方在 `GameUtils.GetSortedNoteMiniGuidsForRelatedCards()` 方法中：当遍历到一张任务线卡牌时，读取此 tag 获取奖励卡的 DBID，然后通过 `GameDbf.Card.GetRecord()` 查找该奖励卡的 `NoteMiniGuid`（用于卡牌收藏界面关联展示的迷你版标识）。

值由 dbf 静态配置（写在 CARD_TAG 中），推测对局中不变化。写入方未在客户端代码中——推测此 tag 由服务端从 dbf 下发到卡牌实体。

## 代码引用

### GameUtils.cs — `GetSortedNoteMiniGuidsForRelatedCards()`（行：882-891）
```csharp
		if (def.IsQuestline())
		{
			int tag3 = def.GetTag(GAME_TAG.QUESTLINE_FINAL_REWARD_DATABASE_ID);
			CardDbfRecord record5 = GameDbf.Card.GetRecord(tag3);
			text = ((record5 != null) ? record5.NoteMiniGuid : null);
			if (!string.IsNullOrEmpty(text))
			{
				list.Add(text);
				return list;
			}
		}
		return list;
```
此方法是 `GetSortedNoteMiniGuidsForRelatedCards()` 的一部分，用于收集卡牌在收藏界面显示的关联卡牌 mini 标识列表。对任务线卡牌，通过此 tag 找到最终奖励卡，将其 mini guid 加入列表。

### GAME_TAG.cs — 枚举定义（行：625）
```csharp
	QUESTLINE_FINAL_REWARD_DATABASE_ID = 1992,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| QUESTLINE | 1987 | 父标记——`IsQuestline()` 返回 true 时才读取此 tag |
| QUEST_REWARD_DATABASE_ID | 1302 | 功能对应——普通任务（非任务线）用此 tag 存储奖励卡 DBID，逻辑模式相同 |
| QUESTLINE_PART | 1993 | 同系统——标识当前任务线阶段（1/2/3） |

## 值语义

**类型**：数值（database ID 引用）

此 tag 的值是另一张卡牌的 database ID（整数）。从 dbf 数据看，11 条记录中有 11 个不同的值，每个都是某张奖励卡的 DBID。值由 dbf 静态配置，对局中不变。

## dbf

11 条 CARD_TAG 记录，全部 11 张卡各有一个唯一值（各指向不同的奖励卡 DBID）。无 `isReferenceTag` 或 `isPowerKeywordTag` 标记。值分布：65436, 65723, 67541, 67547, 67550, 67551, 67560, 67610, 67752, 67884, 90829（各 1 条）。
