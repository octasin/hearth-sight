# EMPOWER_PRIEST (1264)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site | `_classify.py` → depth: minimal
> `_query_dbf_tag.py` → 1 record (KEYWORD_TEXT) | `_query_card_tag.py` → 0 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

祭司职业版"祈求"（Empower）关键词工具提示。由 `GetEmpowerTagByClass()` 在检测到 `EMPOWER`（1263）且职业为 PRIEST 时映射到此 tag。

仅有的客户端消费是在 `TooltipPanelManager.GetEmpowerTagByClass()` 中作为 case 分支返回值——没有独立的 HasTag/GetTag 消费，纯粹作为关键词文本检索的索引。tooltip 系统用此 tag ID 去 GameStrings 查找对应的关键词名称和描述文本。

1 条 KEYWORD_TEXT 记录（dbf 工具提示文本）。此 tag 无 CARD_TAG 记录，不同于通用 EMPOWER（1263）有 17 条 CARD_TAG——职业专属的 EMPOWER_* tag 仅用于 tooltip 文本索引，实际卡牌通过通用 EMPOWER tag 标记。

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
EMPOWER_PRIEST 仅在职业为 PRIEST 时作为返回值，供 tooltip 系统查找对应的关键词文本。唯一的客户端引用。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EMPOWER | 1263 | 通用 Empwer 标记——由此映射到本 tag |
| EMPOWER_ROGUE | 1265 | 同映射表——盗贼版 Empwer 关键词 |

## 值语义

**类型**：纯粹的关键词索引（非运行时 tag）

不直接作为 tag 值存储在实体上——仅用作 tooltip 文本查找的 key。由 `GetEmpowerTagByClass()` 动态决定使用哪个 EMPOWER_* 索引。
