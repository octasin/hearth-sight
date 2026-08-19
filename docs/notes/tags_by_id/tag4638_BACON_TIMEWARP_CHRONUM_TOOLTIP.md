# BACON_TIMEWARP_CHRONUM_TOOLTIP (4638)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 1 file, 1 call site | `_classify.py` → depth: standard
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag / HasTag 存在）

## 机制

酒馆战棋 timewarp 工具提示（tooltip）中显示的 chronum（时空币）数量。在 `InputManager.ShowTooltipBattlegroundTimewarpTavern()` 中读取：先检查 GameEntity 是否有此 tag（`HasTag`），有则取其值，无则默认 2。然后加上本地玩家的 `BACON_BLACK_MARKET_EXTRA_CHRONUM`（黑市额外时空币），得到最终显示数值。

此 tag 仅在离替代酒馆还剩 2 回合时（`BACON_TURNS_UNTIL_ALT_TAVERN == 2`）被读取——用于构造 `GAMEPLAY_BACON_TOOLTIP_TIMEWARP_BODY_MINOR` 或 `_MAJOR` 格式字符串，告知玩家下一轮可获得的时空币数量。

### 值的来源

服务端设置于 GameEntity。客户端代码中未找到 SetTag 调用。`HasTag` 检查表明此 tag 可能存在也可能不存在——不存在时回退为默认值 2。

### 生命周期

在鼠标悬停 timewarp 图标时触发读取（`ShowTooltipBattlegroundTimewarpTavern()`），每次显示 tooltip 时实时查询当前值。

## 代码引用

### InputManager.cs — `ShowTooltipBattlegroundTimewarpTavern()`（行：5409-5430）
```csharp
else if (tag2 == 2)
{
	Entity localSidePlayer = GameState.Get().GetLocalSidePlayer();
	int num = gameEntity.HasTag(GAME_TAG.BACON_TIMEWARP_CHRONUM_TOOLTIP) ? gameEntity.GetTag(GAME_TAG.BACON_TIMEWARP_CHRONUM_TOOLTIP) : 2;
	if (localSidePlayer != null)
	{
		num += localSidePlayer.GetTag(GAME_TAG.BACON_BLACK_MARKET_EXTRA_CHRONUM);
	}
	if (tag == 0)
	{
		description = GameStrings.Get(GameStrings.Format("GAMEPLAY_BACON_TOOLTIP_TIMEWARP_BODY_MINOR", new object[]
		{
			num
		}));
	}
	else
	{
		description = GameStrings.Get(GameStrings.Format("GAMEPLAY_BACON_TOOLTIP_TIMEWARP_BODY_MAJOR", new object[]
		{
			num
		}));
	}
}
```
读取 BACON_TIMEWARP_CHRONUM_TOOLTIP 获取基础 chronum 值（默认 2），加上本地玩家的额外 chronum，然后根据 `tag`（已访问次数）选择 MINOR（首次 timewarp）或 MAJOR（后续 timewarp）格式字符串。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_BLACK_MARKET_EXTRA_CHRONUM | 4542 | 同一计算表达式——额外 chronum 加到本 tag 值上，形成最终 tooltip 显示数 |
| BACON_TURNS_UNTIL_ALT_TAVERN | 4529 | 前置条件——仅当其值为 2 时此 tag 才被读取 |
| BACON_TIMES_VISITED_ALT_TAVERN | 4514 | 同一 tooltip 函数——决定用 MINOR 还是 MAJOR 文本 |
| BACON_ALT_TAVERN_IN_PROGRESS | 4451 | 同一级联判断——为真时跳过本 tag 的直接文本路径 |
| BACON_TIMEWARP_TURN1_TOOLTIP | 4635 | 同一 tooltip 函数——其他回合（非 2）时读取的工具提示文本参数 |
| BACON_TIMEWARP_TURN2_TOOLTIP | 4636 | 同一 tooltip 函数——其他回合（非 2）时读取的工具提示文本参数 |

## 值语义

**类型**：整数（时空币数量）

| 值 | 含义 |
|----|------|
| 不存在 | HasTag 返回 false → 使用默认值 2 |
| N | 基础 chronum 数量，加上 BLACK_MARKET 额外值后为最终 tooltip 显示值 |
