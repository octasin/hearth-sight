# PET_EVENT_ID (4038)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

PET_EVENT_ID 是宠物事件 ID tag。客户端代码将其列为可识别的 tag 变更类型之一（出现在 Card.cs 的 tag 变更处理链中），但无实际处理逻辑——当 tag 值为 PET_EVENT_ID 时，代码跳过当前分支且不执行任何操作（相当于显式 no-op 占位）。

dbf 中无任何记录——此 tag 不在任何卡牌的 CARD_TAG 中，也无 KEYWORD_TEXT。从名称推断：服务端可能用此 tag 传递宠物相关事件 ID（如动画触发 ID、互动事件编号），客户端仅需知道该枚举存在但不做本地处理。

## 代码引用

### Card.cs — tag 变更处理链（行：3388）
```csharp
else if (tag <= GAME_TAG.PET_TREATS_GENERATED)
{
	if (tag <= GAME_TAG.BACON_TURNS_TILL_ACTIVE)
	{
		if (tag != GAME_TAG.PET_EVENT_ID)
		{
			if (tag != GAME_TAG.BACON_TURNS_TILL_ACTIVE)
			{
				goto IL_A24;
			}
			// BACON_TURNS_TILL_ACTIVE 处理...
```
PET_EVENT_ID 出现在两层范围判断内部：先按 `PET_TREATS_GENERATED` 分组，再按 `BACON_TURNS_TILL_ACTIVE` 筛选。代码显式将 `tag == PET_EVENT_ID` 与 `tag == BACON_TURNS_TILL_ACTIVE` 分离开——如果是 PET_EVENT_ID 则跳过内层 `goto IL_A24`，不执行任何 UI 响应。这是典型的 enum_only 模式——tag 被枚举链识别但无处理逻辑（tag == PET_EVENT_ID 时外部 if 条件为 false，跳过整个分支体）。

### GAME_TAG.cs — 枚举定义（行：2203）
```csharp
PET_EVENT_ID,
```

注：PET_EVENT_ID 未显式赋值，在枚举中紧跟 PET_VARIANT_ID = 4037，按 C# 自动递增规则值为 4038。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PET_ENTITY | 4017 | 宠物实体——同属宠物系统，底层实体标记 |
| PET_VARIANT_ID | 4037 | 枚举中相邻——宠物外观变体 ID |

## 值语义

客户端代码不读取此 tag 的值——仅在变更通知链中检查是否匹配此枚举。dbf 无记录，值语义完全由服务端定义。
