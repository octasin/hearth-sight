# COLLECTIBLE (321)

> **Tier 1** 🔵 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 11855 records (CARD_TAG 10588 + DECK_RULESET_RULE/SUBSET_RULE 1267) | `_query_card_tag.py` → 10588 cards

## 机制

COLLECTIBLE 是一个布尔 tag，标记一张卡牌是否为"可收藏卡牌"。值为 1 的卡牌可被玩家开包获得、放入构筑、制作/分解；值为 0 或未设置的卡牌为衍生 token、英雄技能、附魔等不可收藏实体。

客户端在 GameDbfIndex 初始化时读取所有卡牌的 COLLECTIBLE 值，构建可收藏卡牌索引。之后 `IsCardCollectible()`、AlphaTool 调试浏览器等子系统查询此索引来决定展示/隐藏哪些卡牌。

dbf 中共 10588 条 CARD_TAG 记录：7948 条值为 1（可收藏），2640 条值为 0（不可收藏）。此外 DECK_RULESET_RULE 和 SUBSET_RULE 中也有 1267 条引用此 tag，用于套牌规则限制和子集划分。

### 值的来源

dbf 静态配置——CARD_TAG 表中每条记录包含 `CardId` + `TagId`(321) + `TagValue`(0/1)。游戏启动时加载一次，运行时只读。未显式设置 COLLECTIBLE 的卡牌的查询返回 0（默认不可收藏）。

### 生命周期

静态数据，游戏启动时在 `GameDbfIndex.PostProcessDbfLoad_Card()` 中一次性读入，对局中不改变。

## 代码引用

### GameUtils.cs — `IsCardCollectible()`（行：69-72）
```csharp
public static bool IsCardCollectible(string cardId)
{
	return GameUtils.GetCardTagValue(cardId, GAME_TAG.COLLECTIBLE) == 1;
}
```
公开便利方法——按 cardId 判断可收藏性。

### GameDbfIndex.cs — `OnCardAdded()`（行：198-216）
```csharp
public void OnCardAdded(CardDbfRecord cardRecord)
{
	int id = cardRecord.ID;
	bool flag = this.GetCardTagValue(id, GAME_TAG.COLLECTIBLE) == 1;
	string noteMiniGuid = cardRecord.NoteMiniGuid;
	this.m_cardsByCardId[noteMiniGuid] = cardRecord;
	this.m_allCardDbIds.Add(id);
	this.m_allCardIds.Add(noteMiniGuid);
	if (flag)
	{
		this.m_collectibleCardCount++;
		this.m_collectibleCardIds.Add(noteMiniGuid);
		this.m_collectibleCardDbIds.Add(id);
	}
```
加载每张卡时读取 COLLECTIBLE。值为 1 的加入 `m_collectibleCardIds` / `m_collectibleCardDbIds` 并递增计数；所有卡（含不可收藏）均记入全量列表。

### AlphaTool.cs — 调试浏览器过滤（行：753）
```csharp
&& (this.m_debugBrowserCurrentCollectible < 0 || keyValuePair.Value.GetTag(GAME_TAG.COLLECTIBLE) == this.m_debugBrowserCurrentCollectible)
```
内置调试浏览器的卡牌浏览过滤条件。`m_debugBrowserCurrentCollectible` 可选 0（仅不可收藏）、1（仅可收藏）、-1（不过滤）。AlphaTool.cs 行 3681 处 `GetFilteredCardIds()` 中有相同的过滤逻辑，用于批量导出功能。

### GAME_TAG.cs — 枚举定义（行：431）
```csharp
COLLECTIBLE = 321,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 10588 | 值分布 {1: 7948, 0: 2640}；isReferenceTag=0；isPowerKeywordTag=0 |
| DECK_RULESET_RULE | — | 套牌规则引用——要求套牌中的卡牌 COLLECTIBLE=1 |
| SUBSET_RULE | — | 子集规则引用——按 COLLECTIBLE 值划分子集 |

其他 dbf 来源合计 1267 条记录。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IS_BACON_POOL_MINION | 1456 | 同模式——酒馆战棋随从池的对应筛选 tag，`IsCardInBattlegroundsPool()` 中与 COLLECTIBLE 平行使用 |
| BACON_HERO_CAN_BE_DRAFTED | 1491 | 同模式——酒馆战棋英雄选将池的对应筛选 tag，同一方法中与 IS_BACON_POOL_MINION OR 组合 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或未设置 | 不可收藏——衍生 token、英雄技能、附魔等 |
| 1 | 可收藏——可开包获得、制作、分解、加入构筑 |
