# PREPARED (4727)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 3 call sites | `_classify.py` → depth: standard
> `_query_dbf_tag.py` → 1 record (KEYWORD_TEXT) | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

"准备"关键词工具提示系统中"已准备"次数的计数器。与 `PREPARE`（4354，基础关键词标记）和 `PREPARING`（4726，准备中布尔标记）组成三方状态机。

在 `TooltipPanelManager` 处理 tooltip 时，PREPARED 的值决定显示哪个阶段：
- `PREPARED == 0`：尚未完成任何准备 → 显示 PREPARE 基础文本
- `PREPARED != 0` 且 `PREPARING != 0`：有完成次数且正在准备中 → 显示 PREPARING 状态文本
- `PREPARED != 0` 且 `PREPARING == 0`：准备已完成（不在准备中）→ 显示 PREPARED 状态文本

显示 PREPARING 或 PREPARED 文本时，`PREPARED - 1` 和 `PREPARED` 分别作为格式参数 `{0}` 和 `{1}`，呈现"第 N-1 次准备，共需 N 次"的进度语义。

### 值的来源

运行时由服务端 power 脚本设置。客户端代码中未找到 SetTag 调用。

### 生命周期

在对局中随准备进度变化而递增。每次鼠标悬停触发 tooltip 时读取当前值。

## 代码引用

### TooltipPanelManager.cs — 关键词 tooltip 处理（行：1855-1888）
```csharp
if (tag == GAME_TAG.PREPARE || tag == GAME_TAG.PREPARING || tag == GAME_TAG.PREPARED)
{
	bool flag2 = entityBase.GetTag(GAME_TAG.PREPARING) != 0;
	int tag6 = entityBase.GetTag(GAME_TAG.PREPARED);
	int num9 = tag6 - 1;
	GAME_TAG game_TAG = GAME_TAG.PREPARE;
	if (tag6 != 0)
	{
		game_TAG = (flag2 ? GAME_TAG.PREPARING : GAME_TAG.PREPARED);
	}
	if (tag != game_TAG)
	{
		return false;
	}
	string keywordName7 = GameStrings.GetKeywordName(tag);
	string description6 = string.Empty;
	if (game_TAG != GAME_TAG.PREPARE)
	{
		if (game_TAG - GAME_TAG.PREPARING > 1)
		{
			return false;
		}
		description6 = GameStrings.Format(GameStrings.GetKeywordTextKey(tag), new object[]
		{
			num9,
			tag6
		});
	}
	else
	{
		description6 = GameStrings.GetKeywordText(tag);
	}
	this.SetupTooltipPanel(keywordName7, description6);
	return true;
}
```
PREPARED 作为整数计数器驱动三方状态机的分支选择。`tag6`（即 PREPARED 值）为 0 时回退到 PREPARE；非 0 时根据 PREPARING 布尔值选择 PREPARING 或 PREPARED。tooltip 参数为 `{0}=tag6-1, {1}=tag6`。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PREPARE | 4354 | 同一三方状态机——基础关键词标记 |
| PREPARING | 4726 | 同一三方状态机——"准备中"布尔开关 |

## 值语义

**类型**：整数（完成准备次数的计数器）

| 值 | 含义 |
|----|------|
| 0 | 尚未完成任何准备——tooltip 回退显示 PREPARE 基础文本 |
| 1+ | 已完成 N 次准备——tooltip 根据 PREPARING 状态选择 PREPARING 或 PREPARED 文本，参数为 {N-1, N} |
