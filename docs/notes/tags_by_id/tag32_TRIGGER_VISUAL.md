# TRIGGER_VISUAL (32)

## 机制

此 tag 标记一张随从是否拥有"触发式效果"（如"在你的回合结束时..."、"在你使用一张法术后..."等扳机图标提示）。当一张卡牌拥有触发式异能时，游戏通过此 tag 决定是否在其卡面上显示触发式效果的视觉提示（从游戏实际表现观察，体现为卡面上的金色齿轮状图标和闪烁特效），提醒玩家该随从有待触发的效果。

此 tag 主要由 Power 处理系统在解析卡牌文本时写入（3649 条 CARD_TAG 记录中 3644 条同时带有 `isPowerKeywordTag=1`，说明此 tag 是由 Power 关键词解析自动设置的）。服务端在卡牌文本解析后设置此值，客户端读取用于视觉展示。

### 值的来源

值由服务端 Power 关键词解析系统在生成卡牌实体时设置。从 `_query_card_tag.py` 结果看，所有 3649 条记录值均为 1（布尔型标记），表示服务端根据卡牌文本中的触发式关键词（如"在每个回合结束时"等）自动判定该卡牌是否有触发效果并设置此 tag。

### 生命周期

- **写入时机**：卡牌实体被创建/进入对局时，Power 系统解析卡牌文本后设置
- **读取时机**：客户端在渲染卡牌时调用 `HasTriggerVisual()` 读取；卡牌 tag 变化时 `OnTagChanged` 触发视觉刷新；法术回溯时从快照恢复
- **变化性**：对局中可能因光环/附魔效果而改变（如果效果添加/移除了触发式能力），但大多数情况下保持不变

## 代码引用

### EntityBase.cs — `HasTriggerVisual()`（行：212-215）
```csharp
	public bool HasTriggerVisual()
	{
		return this.HasTag(GAME_TAG.TRIGGER_VISUAL);
	}
```
此方法是客户端判断卡牌是否有触发式视觉效果的入口。直接在实体上调用 `HasTag(TRIGGER_VISUAL)` 查询。

### Card.cs — `OnTagChanged()`（行：2989-3010）
```csharp
	public void OnTagChanged(TagDelta change, bool fromShowEntity)
	{
		if (TagVisualConfiguration.Get() != null)
		{
			TagVisualConfiguration.Get().ProcessTagChange((GAME_TAG)change.tag, this, fromShowEntity, change);
		}
		GAME_TAG tag = (GAME_TAG)change.tag;
		// ... 大量 tag 分支判断 ...
		if (tag <= GAME_TAG.TRIGGER_VISUAL)
		{
			if (tag != GAME_TAG.TAG_SCRIPT_DATA_NUM_1)
			{
				if (tag != GAME_TAG.TRIGGER_VISUAL)
				{
					goto IL_A24;
				}
				goto IL_817;
			}
		}
	}
```
当 `TRIGGER_VISUAL` 发生变化时，`OnTagChanged` 会跳转到视觉更新处理分支（IL_817），触发卡牌的视觉效果刷新。`TagVisualConfiguration.ProcessTagChange` 也会收到此变化通知。此方法展示的是客户端如何响应 tag 变化的完整调用链。

### RewindGameSpellController.cs — tag 快照列表（行：193-209）
```csharp
	GAME_TAG.ATK,
	GAME_TAG.SILENCED,
	GAME_TAG.IMMUNE,
	GAME_TAG.DIVINE_SHIELD,
	GAME_TAG.TAUNT,
	GAME_TAG.REBORN,
	GAME_TAG.DEATHRATTLE,
	GAME_TAG.LIFESTEAL,
	GAME_TAG.TRIGGER_VISUAL,
	GAME_TAG.POISONOUS,
	GAME_TAG.BATTLECRY,
	GAME_TAG.SPELLPOWER,
	// ...
```
`TRIGGER_VISUAL` 被列入法术回溯（Rewind）时需要保存和恢复的 tag 列表。当法术动画回滚时，此 tag 的值会从快照中恢复，确保触发式视觉效果的正确性。注意此列表同时包含 `BATTLECRY` 和 `DEATHRATTLE`——两者与 `TRIGGER_VISUAL` 在视觉展示上属于同一体系。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BATTLECRY | 218 | 同为触发式效果关键词，在 RewindGameSpellController 中一起快照 |
| DEATHRATTLE | 217 | 同为触发式效果关键词，在 RewindGameSpellController 中一起快照 |
| LOCK_VISUAL | 23 | 同一视觉系统，EntityBase 中相邻的 `HasLockVisual()` 查询方法 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 有触发式效果，显示视觉提示 |
| 0 | 无触发式效果，不显示提示 |
