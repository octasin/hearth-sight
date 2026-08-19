# EMPOWER_ROGUE (1265)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site | `_classify.py` → depth: minimal
> `_query_dbf_tag.py` → 1 record (KEYWORD_TEXT) | `_query_card_tag.py` → 0 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

潜行者（盗贼）职业版"祈求"（Empower）关键词工具提示。由 `GetEmpowerTagByClass()` 在检测到 `EMPOWER`（1263）且职业为 ROGUE 时映射到此 tag。

消费模式与 `EMPOWER_PRIEST`（1264）完全一致——仅作为关键词文本检索索引，无独立 HasTag/GetTag 消费。tooltip 系统用此 tag ID 去 GameStrings 查找盗贼版的"祈求"描述文本。

1 条 KEYWORD_TEXT 记录。无 CARD_TAG 记录。

### 值的来源

运行时通过 `GetEmpowerTagByClass()` 根据职业动态确定。不直接存储在实体上。

### 生命周期

仅在 tooltip 显示时作为关键词文本查找索引使用。

## 代码引用

### TooltipPanelManager.cs — `GetEmpowerTagByClass()`（行：2324-2334）
```csharp
private GAME_TAG GetEmpowerTagByClass(TAG_CLASS tagClass)
{
	GAME_TAG result = GAME_TAG.EMPOWER;
	switch (tagClass)
	{
	case TAG_CLASS.PRIEST:
		result = GAME_TAG.EMPOWER_PRIEST;
		break;
	case TAG_CLASS.ROGUE:
		result = GAME_TAG.EMPOWER_ROGUE;
		break;
	// ... other classes ...
	}
	return result;
}
```
EMPOWER_ROGUE 仅在职业为 ROGUE 时作为返回值，供 tooltip 系统查找对应的关键词文本。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EMPOWER | 1263 | 通用 Empwer 标记——由此映射到本 tag |
| EMPOWER_PRIEST | 1264 | 同映射表——祭司版 Empwer 关键词 |

## 值语义

**类型**：纯粹的关键词索引（非运行时 tag）

不直接作为 tag 值存储在实体上——仅用作 tooltip 文本查找的 key。由 `GetEmpowerTagByClass()` 动态决定使用哪个 EMPOWER_* 索引。
