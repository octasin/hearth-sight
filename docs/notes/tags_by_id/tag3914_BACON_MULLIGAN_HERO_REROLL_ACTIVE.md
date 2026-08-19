# BACON_MULLIGAN_HERO_REROLL_ACTIVE (3914)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

标记酒馆战棋对局中是否启用了英雄重选（hero reroll）功能。当此 tag 存在于 GameEntity 上时，玩家在酒馆战棋的 Mulligan（选英雄）阶段会看到一个重选按钮，允许消耗资源重新随机英雄选项。

此 tag 的作用分为两部分：在 Mulligan 阶段控制 FTUE（首次用户体验）提示的显示条件，以及在英雄选择界面的 PlayerLeaderboard 中控制重选按钮的可见性。

值的来源：此 tag 在客户端代码中仅被读取（HasTag），写入方未在客户端代码中。值应为服务端根据游戏规则（如是否购买了重选特权、是否为特定活动期间）在 GameEntity 上设置。

### 生命周期

对局开始时的 Mulligan 阶段读取，判断是否展示重选按钮。对局过程中不会变化。

## 代码引用

### MulliganManager.cs — `ShowRerollButtonFTUENotificationIfNeeded()`（行：1841）

```csharp
private void ShowRerollButtonFTUENotificationIfNeeded(List<global::Card> startingCards)
{
	long num;
	GameSaveDataManager.Get().GetSubkeyValue(GameSaveKeyId.FTUE, GameSaveKeySubkeyId.FTUE_HAS_SEEN_BG_REROLL_TOOLTIP, out num);
	if (num > 0L)
	{
		return;
	}
	if (!GameState.Get().GetGameEntity().HasTag(GAME_TAG.BACON_MULLIGAN_HERO_REROLL_ACTIVE))
	{
		return;
	}
	int count = startingCards.Count;
	if (count == 0)
	{
		return;
	}
```

检查 `GameEntity` 是否存在此 tag，决定是否显示重选按钮的 FTUE 教学提示。仅在玩家未见过该提示时触发。

### PlayerLeaderboardMainCardActor.cs — `ShowHeroRerollButton()`（行：164）

```csharp
if (this.m_heroRerollButton != null)
{
	GameEntity gameEntity = GameState.Get().GetGameEntity();
	bool flag = this.m_showHeroRerollButton && (gameEntity == null || gameEntity.HasTag(GAME_TAG.BACON_MULLIGAN_HERO_REROLL_ACTIVE));
	this.m_heroRerollButton.gameObject.SetActive(flag);
	this.UpdateRerollButtonEnabledState(overrideEnabled);
	if (flag)
	{
		this.UpdateRerollButtonText();
	}
}
```

在英雄选择界面的主卡 actor 中，通过检查 `GameEntity` 上是否存在此 tag 来决定重选按钮的激活/隐藏状态。`this.m_showHeroRerollButton` 是另一个本地开关，两者均为 true 时才显示按钮。

## 关联 tag

无明确关联 tag。

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 存在（HasTag = true） | 对局启用英雄重选功能 |
| 不存在（HasTag = false） | 对局不启用英雄重选功能 |

值由服务端在 GameEntity 上设置，客户端仅做存在性检测。
