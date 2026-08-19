# PLAYSTATE (17)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 7 files, 11 call sites | `_classify.py` → depth: deep
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

记录玩家当前对局状态（TAG_PLAYSTATE 枚举）。核心状态包括：PLAYING（对局中）、WON（胜利）、LOST（失败）、CONCEDED（认输）、TIED（平局）。

**消费模式**：客户端几乎所有对 PLAYSTATE 的读写都通过封装方法，而非直接 GetTag/SetTag。主要路径：

- **GameState.PreprocessRealTimeTagChange**：监控 PLAYSTATE 变化，调用 `GameUtils.IsGameOverTag()` 判定是否为终局状态（WON/LOST/CONCEDED/TIED），若是则触发 `OnRealTimeGameOver()`。
- **Player.OnRealTimeTagChanged**：响应 PLAYSTATE 变化，通过 `GameUtils.IsPreGameOverPlayState()` 判定灰度（提前触发结算等待）。
- **Player.OnOpposingPlayerTagChanged**：监听对手的 PLAYSTATE 变化，在对手移除非 PLAYING 状态时更新 UI。
- **Player.OnTagChanged**：静态 tag 变更处理。
- **其他文件**：Tags.cs（枚举映射）、MercenariesEndOfGameSpell（佣兵模式结束法术）、HeroCardSwitcher（英雄切换）、ZoneSecret（奥秘区）、TutorialProgressScreen（教程进度）。

### 值的来源

服务端根据游戏结果设置。客户端代码中未找到 SetTag 调用。

### 生命周期

对局中初始为 PLAYING。当一方满足胜利/失败条件时服务端更新。变化时通过 GameState 和 Player 的多层 handler 链逐级处理——从实时预处理到静态 tag 变更通知到 UI 响应。

## 代码引用

### GameState.cs — 实时 TAG 变更预处理（行：1363-1387）
```csharp
private void PreprocessRealTimeTagChange(global::Entity entity, Network.HistTagChange change)
{
	GAME_TAG tag = (GAME_TAG)change.Tag;
	if (tag != GAME_TAG.PLAYSTATE)
	{
		if (tag != GAME_TAG.CANT_PLAY) { ... }
	}
	else if (GameUtils.IsGameOverTag(change.Entity, change.Tag, change.Value))
	{
		this.OnRealTimeGameOver(change);
		return;
	}
}
```
GameState 实时预处理——PLAYSTATE 变化时检查是否为终局状态（IsGameOverTag），触发 OnRealTimeGameOver 进入结算流程。

### Player.cs — 实时 TAG 变更（行：1017-1034）
```csharp
public override void OnRealTimeTagChanged(Network.HistTagChange change)
{
	GAME_TAG tag = (GAME_TAG)change.Tag;
	if (tag <= GAME_TAG.COMBO_ACTIVE)
	{
		if (tag != GAME_TAG.PLAYSTATE)
		{
			if (tag != GAME_TAG.COMBO_ACTIVE) { return; }
			this.SetRealTimeComboActive(change.Value);
			return;
		}
		else
		{
			TAG_PLAYSTATE value = (TAG_PLAYSTATE)change.Value;
			if (GameUtils.IsPreGameOverPlayState(value))
			// ... pre-game-over handling ...
		}
	}
}
```
Player 层实时处理——捕获 PLAYSTATE 变化，检查是否为 "pre game over" 状态（结束前过渡），触发相应逻辑。

### Player.cs — 对手 tag 变更（行：1746-1751）
```csharp
private void OnOpposingPlayerTagChanged(TagDelta change)
{
	GAME_TAG tag = (GAME_TAG)change.tag;
	if (tag <= GAME_TAG.NUM_TURNS_LEFT)
	{
		if (tag != GAME_TAG.PLAYSTATE)
		{
			if (tag != GAME_TAG.RESOURCES) { ... }
```
响应对手 PLAYSTATE 改变——当对手段落发生变化时，UI 可能需要更新。

### Tags.cs — 枚举值映射（行：23）
```csharp
// Tags.cs 中 PLAYSTATE 被用于 tag 值映射/解析
```
Tags 辅助类中使用 PLAYSTATE 进行 tag 枚举值和名称之间的转换。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_PLAYER | 23 | 同一 OnTagChanged 级联判断块——回合切换与游戏结束共用 handler |
| COMBO_ACTIVE | 266 | 同一 OnRealTimeTagChanged 级联判断块——实时 tag 变更的并列分支 |
| RESOURCES | 26 | OnOpposingPlayerTagChanged 并行列——对手资源变化与游戏状态变化同路径 |
| NUM_TURNS_LEFT | 272 | OnOpposingPlayerTagChanged 并行列——剩余回合数判断与游戏状态同路径 |

## 值语义

**类型**：枚举（TAG_PLAYSTATE）

| 值 | 枚举 | 含义 |
|----|------|------|
| 0 | INVALID | 无效状态 |
| 1 | PLAYING | 对局进行中 |
| 2 | WINNING | 正在结算胜利 |
| 3 | LOSING | 正在结算失败 |
| 4 | WON | 已胜利 |
| 5 | LOST | 已失败 |
| 6 | TIED | 平局 |
| 7 | CONCEDED | 认输 |
