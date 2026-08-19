# BACON_SHOW_HEROPOWER_BUDDY_AS_EVOLVING_BIG_CARD (2943)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 2 records (CARD_TAG 2) | `_query_card_tag.py` → 2 cards
> 🔵 客户端可验证

## 机制

BACON_SHOW_HEROPOWER_BUDDY_AS_EVOLVING_BIG_CARD 控制酒馆战棋中英雄技能伙伴（heropower buddy）的大头卡（BigCard）展示方式。拥有此 tag 的卡牌在大头卡中不是展示自身，而是展示一个"进化版"的外观——实际显示的是当前英雄对应基础英雄 ID 的卡牌定义（EntityDef）。

在 `BigCard.SetupActor()` 中，当 EntityDef 有此 tag 且存在英雄实体时，游戏读取英雄技能的 `BACON_HEROPOWER_BASE_HERO_ID` tag 获取基础英雄的 card DBID，然后用那个基础英雄的 EntityDef 来渲染大头卡的外观。这意味着大头卡展示的不是伙伴本身，而是伙伴所对应的基础英雄。

该 tag 的值来自 dbf 卡牌静态配置（CARD_TAG 表），2 张卡牌拥有此 tag，值均为 1。

### 值的来源

dbf 静态配置（CARD_TAG 表）。2 张卡牌预设为 1。

### 生命周期

对局开始时随卡牌定义加载。在 BigCard 渲染时被检查。对局中值不变化。

## 代码引用

### BigCard.cs — `SetupActor()`（行：2048-2057）

```csharp
Actor actor2 = null;
if (entityDef2.HasTag(GAME_TAG.BACON_SHOW_HEROPOWER_BUDDY_AS_EVOLVING_BIG_CARD) && entity2 != null && !(actor.GetCard().GetZone() is ZoneTeammatePlay))
{
	Entity heroPower = entity2.GetHeroPower();
	if (heroPower != null)
	{
		int tag = heroPower.GetTag(GAME_TAG.BACON_HEROPOWER_BASE_HERO_ID);
		EntityDef entityDef3 = DefLoader.Get().GetEntityDef(tag, true);
		if (entityDef3 == null)
		{
			Log.Gameplay.PrintError("BigCard.SetupActor(): Unable to load EntityDef for card ID {0}.", new object[]
```

**消费代码**：三个条件同时满足时触发：(1) EntityDef 拥有此 tag，(2) 英雄实体存在，(3) 不在队友出牌区。然后从英雄技能的 `BACON_HEROPOWER_BASE_HERO_ID` 读取基础英雄 DBID，加载该英雄的 EntityDef 用于大头卡渲染。

代码片段未完整展示——后续使用 `entityDef3` 设置 actor2 的外观。如果 entityDef3 加载失败，记录错误日志。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_HEROPOWER_BASE_HERO_ID | 2376 | BigCard 渲染链——BACON_SHOW_HEROPOWER_BUDDY_AS_EVOLVING_BIG_CARD 标记触发后，通过 BACON_HEROPOWER_BASE_HERO_ID 查找要显示的基础英雄 |

## 值语义

**类型**：布尔

| 值 | 含义 | 卡牌数 |
|----|------|--------|
| 1 | 大头卡不展示自身，改为展示对应基础英雄的外观 | 2 |
| 0 / 无此 tag | 正常展示自身大头卡 | 其余所有卡牌 |

## dbf

2 条记录，全部来自 CARD_TAG，值均为 1。拥有此 tag 的卡牌在非队友区的大头卡中会被替换为基础英雄外观。
