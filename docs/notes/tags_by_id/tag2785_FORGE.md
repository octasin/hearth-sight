# FORGE (2785)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 3 call sites
> 🔵 客户端可验证 | `_query_dbf_tag.py` → 25 records (CARD_TAG 23 + KEYWORD_TEXT 1 + SUBSET_RULE 1) | `_query_card_tag.py` → 23 cards

## 机制

FORGE 是炉石传说中"锻造"关键词的 tag。带有锻造关键词的卡牌在手牌中时，玩家可以花费 2 点法力将其"锻造"为更强版本（FORGED 形态）。锻造是"可交易"（Tradeable）机制的变体——两者都是手牌中的卡牌动作选项（deck action option）。

客户端代码展示了三种消费模式：
1. **`IsForgeable()`**：判断实体是否为可锻造卡牌——供 UI 层显示锻造交互按钮。
2. **`IsDeckActionOption()`**：在 Network 层判断 PowerKeyword 是否为 FORGE，用于确定该选项是否为一个"牌组动作选项"（deck action option，即可从手牌中触发的地面动作）。
3. **Tag 变更响应**：当 FORGE tag 被设置到实体上时，触发 `UpdateAllComponents(true)` 刷新卡牌全部组件——用于卡牌加载时的外观初始化。注意与 BACON_COSTS_HEALTH_TO_BUY 的分支不同：BACON_COSTS_HEALTH_TO_BUY 仅调用 `UpdateMeshComponents()`，FORGE 触发的是全面刷新。

dbf 中 23 张卡牌持有此 tag，值均为 1。其中 21 条为 `isPowerKeywordTag=1`（标记为强力关键字），2 条为 `isReferenceTag=1`。锻造后的卡牌版本由 `FORGES_INTO`（3074）tag 指向。

写入方未在客户端代码中——FORGE tag 由 dbf 静态数据在卡牌载入时设定。锻造操作本身（花费法力、替换卡牌）由服务端 power 脚本处理。

### 值的来源

dbf 静态表（CARD_TAG）。23 张可锻造卡牌在 CARD_TAG 中预设值为 1。对局中不变化——锻造是否已完成由服务端追踪，与 FORGE tag 的值无关。

### 生命周期

卡牌载入时由 dbf 设定，对局中不变。锻造操作本身不修改 FORGE tag——它是标记卡牌"可被锻造"的属性，不是"已锻造"的状态。已锻造状态由 `FORGED` (3011) tag 追踪。

## 代码引用

### EntityBase.cs — `IsForgeable()`（行：1230）
```csharp
// Token: 0x060130CF RID: 78031 RVA: 0x0011B623 File Offset: 0x00119823
public bool IsForgeable()
{
	return this.HasTag(GAME_TAG.FORGE);
}
```

实体属性查询方法——供 UI 系统判断卡牌是否可以锻造。与 `IsTradeable()` 和 `IsShatterable()` 并列，展示了"可锻造"作为手牌交互动作类型的统一接口模式。

### Network.cs — `IsDeckActionOption()`（行：12204）
```csharp
// Token: 0x0600E8B6 RID: 59574 RVA: 0x00548174 File Offset: 0x00546374
public bool IsDeckActionOption()
{
	GAME_TAG powerKeyword = this.PowerKeyword;
	return powerKeyword == GAME_TAG.TRADEABLE || powerKeyword == GAME_TAG.FORGE || powerKeyword == GAME_TAG.PREPARE || powerKeyword == GAME_TAG.BACON_DUO_PASSABLE;
}
```

在 Network 层的 Option 包解析中，判断当前选项的 PowerKeyword 是否为 FORGE。FORGE 与 TRADEABLE、PREPARE、BACON_DUO_PASSABLE 同属"牌组动作选项"类别——这些都是可在手牌中触发、不涉及打出卡牌的交互动作。

### Card.cs — Tag 变更响应（行：3235）
```csharp
if (tag != GAME_TAG.FORGE)
{
	if (tag != GAME_TAG.BACON_COSTS_HEALTH_TO_BUY)
	{
		goto IL_A24;
	}
	if (this.m_actor != null)
	{
		this.m_actor.UpdateMeshComponents();
		goto IL_A24;
	}
	goto IL_A24;
}
else
{
	if (this.m_actor != null)
	{
		this.m_actor.UpdateAllComponents(true);
		goto IL_A24;
	}
	goto IL_A24;
}
```

在 Card 的 tag 变更处理中（一个大型 switch-like 的 if-else 链），FORGE 和 BACON_COSTS_HEALTH_TO_BUY 在同一个代码聚合分支中处理，但调用的方法不同：
- 当 tag 是 **FORGE** 时，调用 `UpdateAllComponents(true)` 刷新卡牌全部组件——用于卡牌加载时基于锻造属性的外观初始化。
- 当 tag 是 **BACON_COSTS_HEALTH_TO_BUY** 时，调用 `UpdateMeshComponents()` 仅刷新 mesh 组件。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORGED | 3011 | 标记卡牌已被锻造——FORGE 是"可锻造"，FORGED 是"已锻造完成" |
| FORGES_INTO | 3074 | 引用锻造后的目标卡牌——指向锻造完成后的升级版卡牌 ID |
| FORGE_REVEALED | 3070 | 与锻造系统相关的揭示状态标记 |
| IS_USING_FORGE_OPTION | 2869 | 锻造操作进行中的状态标记——玩家正在使用锻造选项 |
| TRADEABLE | 1720 | 同为手牌牌组动作选项（deck action option），在 `IsDeckActionOption()` 中共用同一代码路径 |
| PREPARE | 4354 | 同为手牌牌组动作选项 |
| BACON_DUO_PASSABLE | 3178 | 同为手牌牌组动作选项 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不可锻造 |
| 1 | 可锻造——玩家可在手牌中花费法力将其锻造为升级版本 |
