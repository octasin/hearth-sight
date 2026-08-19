# END_OF_TURN_TRIGGER (3744)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 220 records (CARD_TAG.json) | `_query_card_tag.py` → 220 cards
> 🔵 客户端可验证

## 机制

END_OF_TURN_TRIGGER 是一个标记卡牌是否拥有"回合结束时触发"效果的布尔型 tag。客户端通过 `HasEndOfTurnTrigger()` 方法封装对此 tag 的查询，便于统一判断实体是否具备回合结束触发能力。

客户端在两个位置使用此 tag：

1. **EntityBase.HasEndOfTurnTrigger()**：属性方法，直接返回 `HasTag(GAME_TAG.END_OF_TURN_TRIGGER)`——供其他游戏逻辑查询实体是否有回合结束效果。
2. **Card OnTagChanged 处理链**：在 Card 的 tag 变更处理中，END_OF_TURN_TRIGGER 所在的分支（`tag <= GAME_TAG.END_OF_TURN_TRIGGER`）包含 BACON_TURNS_LEFT_TO_DISCOVER_TRINKET 及其处理逻辑。此处的 END_OF_TURN_TRIGGER 本身作为分支边界，实际处理跳转到 `IL_817`（End Of Turn Trigger 的 UI 更新逻辑）。

从名称推断，此 tag 标记的卡牌在每个回合结束时由服务端 power 脚本触发效果。具体的触发逻辑在服务端，客户端主要负责 UI 状态更新（如高亮、提示等）。

### 值的来源

推测由服务端根据卡牌定义在实体创建时设置。dbf 中 220 张卡牌设置此 tag，值均为 1，且全部标记为 `isPowerKeywordTag`——说明这是一个关键词类 tag，直接关联卡牌能力描述。

### 生命周期

客户端仅读取（HasTag），不写入。推测对局中值不变——卡牌出厂时是否拥有回合结束触发是固定的。

## 代码引用

### EntityBase.cs — `HasEndOfTurnTrigger()`（行 296-299）

```csharp
public bool HasEndOfTurnTrigger()
{
	return this.HasTag(GAME_TAG.END_OF_TURN_TRIGGER);
}
```

封装方法，返回实体是否拥有回合结束触发 tag。此方法紧邻 `HasOverheal()`（查询 OVERHEAL tag）和 `IsEnraged()`（查询 ENRAGED tag），三者同为实体能力查询属性。

### Card.cs — OnTagChanged 处理链（行 3309, 3313）

```csharp
else if (tag <= GAME_TAG.END_OF_TURN_TRIGGER)
{
	if (tag != GAME_TAG.BACON_TURNS_LEFT_TO_DISCOVER_TRINKET)
	{
		if (tag != GAME_TAG.END_OF_TURN_TRIGGER)
		{
			goto IL_A24;
		}
		goto IL_817;
	}
	else
	{
		if (!(this.m_actor != null))
		{
			goto IL_A24;
		}
		BaconTrinketWidget component2 = this.m_actor.GetComponent<BaconTrinketWidget>();
		if (component2 != null)
		{
			component2.UpdateTrinketState(true, false, change.newValue);
```

在 Card 的 OnTagChanged 处理器中，END_OF_TURN_TRIGGER 是分支边界的上限值（`tag <= END_OF_TURN_TRIGGER`）。当 tag 恰好等于 END_OF_TURN_TRIGGER 时跳转到 `IL_817` 处理回合结束触发的 UI 更新。同一分支内还处理 BACON_TURNS_LEFT_TO_DISCOVER_TRINKET 的变化。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERHEAL | 2821 | 同文件相邻——EntityBase 中 HasOverheal() 与 HasEndOfTurnTrigger() 结构相同 |
| ENRAGED | 212 | 同文件相邻——EntityBase 中 IsEnraged() 紧邻 HasEndOfTurnTrigger() |
| BACON_TURNS_LEFT_TO_DISCOVER_TRINKET | 3738 | OnTagChanged 处理链中同一分支（共享 tag <= END_OF_TURN_TRIGGER 范围） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无回合结束触发效果 |
| 1 | 拥有回合结束触发效果 |

所有 220 条 dbf 记录值均为 1。

## dbf

CARD_TAG.json 中有 220 条记录，值均为 1。全部 220 条同时标记为 `isPowerKeywordTag=1`——表明这是一个 power 关键词 tag，与卡牌的回合结束能力关联。无其他 dbf 来源。非 isReferenceTag。
