# BACON_TOTAL_TIMEWARPS_FOR_GAME (4637)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 1 call site | `_classify.py` → depth: standard
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

从名称推断，属于酒馆战棋 timewarp（时光扭曲）机制的一部分——记录本局游戏的总 timewarp 次数上限。在 `BattlegroundsShopChoice.EndShopChoice()` 中，与 `BACON_TIMES_VISITED_ALT_TAVERN`（已访问的替代酒馆次数）比较：当已访问次数 ≥ 总次数上限时，向对方英雄和酒保的 LOCK 法术发送 "NoIcon" 事件隐藏锁定图标。从代码逻辑推断，这表示 timewarp 可用次数已耗尽，不再显示锁定效果。

客户端只读此 tag。客户端代码中未找到 SetTag 调用，推测值由服务端设置。

### 值的来源

服务端设置。客户端代码中未找到 SetTag 调用。

### 生命周期

每次 `EndShopChoice()`（结束酒馆选择阶段）时读取一次。tag 值在一局游戏中推测为固定值（由服务端在游戏初始化时设置），对局中不变化。

## 代码引用

### BattlegroundsShopChoice.cs — `EndShopChoice()`（行：308-325）
```csharp
Actor actor = GameState.Get().GetOpposingSidePlayer().GetHeroCard().GetActor();
GameState gameState = GameState.Get();
GameEntity gameEntity = (gameState != null) ? gameState.GetGameEntity() : null;
int tag = gameEntity.GetTag(GAME_TAG.BACON_TIMES_VISITED_ALT_TAVERN);
int tag2 = gameEntity.GetTag(GAME_TAG.BACON_TOTAL_TIMEWARPS_FOR_GAME);
if (actor != null && tag >= tag2)
{
	Spell spell = actor.GetSpell(SpellType.LOCK);
	if (spell != null)
	{
		spell.GetComponent<PlayMakerFSM>().SendEvent("NoIcon");
	}
	spell = this.m_bartender.GetSpell(SpellType.LOCK);
	if (spell != null)
	{
		spell.GetComponent<PlayMakerFSM>().SendEvent("NoIcon");
	}
}
```
读取本 tag 与 `BACON_TIMES_VISITED_ALT_TAVERN` 比较。当 `visited >= total` 时，向对方英雄和酒保的 LOCK 法术发送 "NoIcon" 事件，移除锁定图标。逻辑含义：已访问次数达标后不再显示 timewarp 锁定效果。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TIMES_VISITED_ALT_TAVERN | 4514 | 同一比较表达式——visited vs total，决定是否隐藏锁定图标 |
| BACON_ALT_TAVERN_SYSTEM_ACTIVE | 4519 | 从名称推断同属 timewarp 机制，控制替代酒馆系统是否激活 |

## 值语义

**类型**：整数（次数上限）

| 值 | 含义 |
|----|------|
| N | 本局 timewarp 总次数上限。已访问次数 ≥ N 时锁定图标隐藏 |
