# BACON_TRIPLED_BASE_MINION_ID3 (3500)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

此 tag 存储酒馆战棋中"三连后的第三个基础随从 ID"。在酒馆战棋中，当玩家三连（triple）随从时，系统会记录被合成的各个原始随从的 ID：`BACON_TRIPLED_BASE_MINION_ID` 记录第一个，`BACON_TRIPLED_BASE_MINION_ID2` 记录第二个，`BACON_TRIPLED_BASE_MINION_ID3` 记录第三个。

此 tag 的消费场景是奇利亚斯（Zilliax）卡牌文本渲染。奇利亚斯是一张由多个模块合成的随从卡牌，其卡牌描述文本中通过 `$1`、`$2`、`$3` 占位符分别引用三个基础随从的名称。`BattlegroundsZilliaxCardTextBuilder` 读取此 tag 获取第三个基础随从 ID，然后解析对应卡牌名称填入 `$3` 占位符。

当此 tag 的值发生变化时，通过 `OnTagChange`（行 98）中的位距判断（`tag - BACON_TRIPLED_BASE_MINION_ID2 <= 1`）触发卡牌文本刷新。由于枚举中 `BACON_TRIPLED_BASE_MINION_ID3` 紧接在 `BACON_TRIPLED_BASE_MINION_ID2 = 3499` 之后（隐式值为 3500），差值为 1，因此此 tag 的变更也落入该刷新条件中。

值的写入方未在客户端代码中。推测由服务端在三连操作完成时设置，记录参与三连合成的各个原始随从的数据库 ID。

## 代码引用

### BattlegroundsZilliaxCardTextBuilder.cs — `BuildCardTextInternal(Entity)`（行：60）
```csharp
protected string BuildCardTextInternal(Entity entity)
{
	string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
	return this.BuildCardText(rawCardTextInHand, new int[]
	{
		this.GetTripleBaseMinionID(entity, GAME_TAG.BACON_TRIPLED_BASE_MINION_ID),
		this.GetTripleBaseMinionID(entity, GAME_TAG.BACON_TRIPLED_BASE_MINION_ID2),
		this.GetTripleBaseMinionID(entity, GAME_TAG.BACON_TRIPLED_BASE_MINION_ID3)
	});
}
```

从 Entity 读取三个三连基础随从 ID（行 60），传入 `BuildCardText` 用于替换卡牌文本模板中的 `$3` 占位符。

### BattlegroundsZilliaxCardTextBuilder.cs — `BuildCardTextInternal(EntityDef)`（行：72）
```csharp
protected string BuildCardTextInternal(EntityDef entityDef)
{
	string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
	return this.BuildCardText(rawCardTextInHand, new int[]
	{
		entityDef.GetTag(GAME_TAG.BACON_TRIPLED_BASE_MINION_ID),
		entityDef.GetTag(GAME_TAG.BACON_TRIPLED_BASE_MINION_ID2),
		entityDef.GetTag(GAME_TAG.BACON_TRIPLED_BASE_MINION_ID3)
	});
}
```

同样的逻辑从 EntityDef 读取（行 72）——用于非对局场景（如卡牌收藏查看）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TRIPLED_BASE_MINION_ID | 1471 | 同一数组中的第一个元素，对应卡牌文本 `$1` 占位符 |
| BACON_TRIPLED_BASE_MINION_ID2 | 3499 | 同一数组中的第二个元素，对应卡牌文本 `$2` 占位符，且 `OnTagChange` 中的位距判断以此 tag 为基准 |

## 值语义

**类型**：引用（卡牌数据库 ID）

| 值 | 含义 |
|----|------|
| 卡牌 DB ID | 参与三连合成的第三个原始随从的数据库 ID |
| 0 或未设置 | 无三连数据或三连涉及的随从不足 3 个 |

该值用于查询卡牌名称以填充卡牌描述文本，不直接影响游戏逻辑。
