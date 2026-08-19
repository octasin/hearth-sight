# VENOMOUS (2853)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> 🔵 客户端可验证 | `_query_dbf_tag.py` → 47 records (CARD_TAG 46 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 46 cards

## 机制

VENOMOUS 是炉石传说中"剧毒"关键词的 tag。剧毒随从造成伤害时，会直接消灭受伤的随从（无论伤害量）。

客户端代码展示了 VENOMOUS 的两种消费模式：
1. **`IsVenomous()`**：属性查询方法，供其他系统判断实体是否为剧毒随从。
2. **Tag 变更响应**（`SetRealTimeIsVenomous()`）：当 VENOMOUS tag 值变化时触发，更新实体的实时剧毒状态。

KEYWORD_TEXT 中 `GLOBAL_KEYWORD_VENOMOUS` / `GLOBAL_KEYWORD_VENOMOUS_TEXT` 为游戏内显示的"剧毒"关键词文本。

注意：剧毒与"毒药"（POISONOUS, 363）是两个不同的关键词。`IsPoisonous()` 方法会同时检查 `POISONOUS` 和 `NON_KEYWORD_POISONOUS`，而 `IsVenomous()` 仅检查 `VENOMOUS`。剧毒的效果（造成伤害即消灭）与毒药的效果（攻击后消灭）机制不同，但两者经常被混淆。

写入方未在客户端代码中——VENOMOUS tag 由 dbf 静态数据在卡牌载入时设定。dbf 中 46 张卡牌值为 1，其中 28 条为 `isPowerKeywordTag=1`（标记为强力关键字）、18 条为 `isReferenceTag=1`。

### 值的来源

dbf 静态数据。46 张剧毒卡牌在 CARD_TAG 中预设值为 1。对局中不变化——这是标记"此随从拥有剧毒能力"的布尔属性。

### 生命周期

卡牌载入时由 dbf 设定，对局中不变。客户端在 tag 变更通知到达时调用 `SetRealTimeIsVenomous()` 更新内部状态。

## 代码引用

### EntityBase.cs — `IsVenomous()`（行：280）
```csharp
// Token: 0x06013058 RID: 77912 RVA: 0x0011AFA9 File Offset: 0x001191A9
public bool IsVenomous()
{
	return this.HasTag(GAME_TAG.VENOMOUS);
}
```

实体属性查询方法——供其他系统判断实体是否为剧毒随从。与 `IsPoisonous()`（检查 POISONOUS 和 NON_KEYWORD_POISONOUS）并列，展示了这两个相似关键词在客户端代码中被分别处理。

### Entity.cs — Tag 变更处理（行：415）
```csharp
if (tag == GAME_TAG.VENOMOUS)
{
	this.SetRealTimeIsVenomous(change.Value);
	return;
}
```

在实体的 tag 变更处理管线中，当变更的 tag 是 VENOMOUS 时，调用 `SetRealTimeIsVenomous()` 更新实时剧毒状态。这是 tag 变更通知的标准消费者模式。

### Entity.cs — Tag 遍历处理（行：2971）
```csharp
if (name == GAME_TAG.VENOMOUS)
{
	this.SetRealTimeIsVenomous(tag.Value);
	continue;
}
```

在另一个 tag 遍历处理分支中，对 VENOMOUS tag 执行同样的 `SetRealTimeIsVenomous()` 操作。与上面的变更处理组成双路径保障。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| POISONOUS | 363 | 同为"毒"类消灭效果关键词。毒药：攻击后消灭受伤随从。剧毒：造成伤害即消灭（不限于攻击）。`IsPoisonous()` 检查 POISONOUS 和 NON_KEYWORD_POISONOUS，`IsVenomous()` 独立检查 VENOMOUS |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非剧毒 |
| 1 | 剧毒——造成伤害时消灭受伤随从 |
