# PREPARING (4726)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 4 call sites | `_classify.py` → depth: standard
> `_query_dbf_tag.py` → 1 record (KEYWORD_TEXT) | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

"准备"关键词工具提示系统的一部分。与 `PREPARE`（4354）和 `PREPARED`（4727）组成三方状态机，控制关键词提示面板显示哪个阶段的文本：

- **PREPARE**（4354）：挂载此 tag 即表示卡牌具有"准备"关键词
- **PREPARING**（4726）：布尔标记——`!= 0` 表示处于"准备中"状态
- **PREPARED**（4727）：整数计数器——已完成的准备次数

在 `TooltipPanelManager` 中，当鼠标悬停触发 tooltip 且 tag 为三者之一时，通过以下逻辑决定最终展示哪个状态：
1. 如果 `PREPARED != 0`（已完成准备），且 `PREPARING != 0`（准备中）→ 显示 PREPARING 状态文本
2. 如果 `PREPARED != 0` 但 `PREPARING == 0` → 显示 PREPARED 状态文本
3. 如果 `PREPARED == 0` → 回退到 PREPARE 基础状态文本

显示时 `PREPARED - 1` 作为 tooltip 格式参数 `{0}`，`PREPARED` 本身作为参数 `{1}`，表示"已完成 N-1 次，总共 N 次"的进度语义。

### 值的来源

运行时由服务端 power 脚本设置。客户端代码中未找到 SetTag 调用。

### 生命周期

每次鼠标悬停触发 tooltip 时读取当前值。在对局中可能多次变化——服务端根据准备的进度更新 PREPARING 和 PREPARED。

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
PREPARING 作为布尔标记（`!= 0`）与 PREPARED 计数器协同判断当前状态，驱动 tooltip 面板显示正确的关键词描述文本。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PREPARE | 4354 | 同一三方状态机——基础关键词标记，挂载此 tag 表示卡牌有"准备"能力 |
| PREPARED | 4727 | 同一三方状态机——已完成准备次数的计数器 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不在"准备中"状态 |
| 1（或非零） | 正在"准备中"——与 PREPARED > 0 同时满足时，tooltip 显示 PREPARING 而非 PREPARED 的文本 |
