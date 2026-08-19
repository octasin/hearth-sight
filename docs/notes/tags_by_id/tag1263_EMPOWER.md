# EMPOWER (1263)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 3 call sites | `_classify.py` → depth: standard
> `_query_dbf_tag.py` → 18 records (CARD_TAG 17 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 17 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

"祈求"关键词工具提示。标记卡牌具有 Empower（祈求）关键词，用于驱动 tooltip 面板显示"祈求"描述文本。

EMPOWER 是职业无关的通用标记。在 `TooltipPanelManager` 的关键词 tooltip 逻辑中，检测到 `GAME_TAG.EMPOWER` 时，会根据实体职业（`entityBase.GetClass()`）通过 `GetEmpowerTagByClass()` 映射到职业专属的 EMPOWER_* tag——如 PRIEST → EMPOWER_PRIEST (1264)、ROGUE → EMPOWER_ROGUE (1265)。这驱动 tooltip 显示对应职业的"祈求"文本。

特殊处理：
- **编辑模式**：检查套牌是否包含加拉克隆（Galakrond）卡牌，如果有则按套牌职业映射
- **对局模式**：检查玩家是否有 `PROXY_GALAKROND`，如果有则通过代理实体获取职业并映射

17 条 CARD_TAG 记录（value 固定为 1），1 条 KEYWORD_TEXT。这是一个典型的关键词标记 tag——dbf 中挂载此 tag 表示卡牌具有 Empower 关键词。

### 值的来源

dbf 静态配置（CARD_TAG）。运行时通过 `GetEmpowerTagByClass()` 动态映射到职业专属 EMPOWER tag。

### 生命周期

仅在鼠标悬停触发 tooltip 时被检测。值在对局中不变化。

## 代码引用

### TooltipPanelManager.cs — 关键词检测与职业映射（行：1898-1913）
```csharp
if (tag == GAME_TAG.EMPOWER)
{
	if (entityBase.GetClass() != TAG_CLASS.NEUTRAL)
	{
		tag = this.GetEmpowerTagByClass(entityBase.GetClass());
	}
	if (CollectionManager.Get().IsInEditMode())
	{
		CollectionDeck editedDeck = CollectionManager.Get().GetEditedDeck();
		string galakrondCardIdByClass = GameUtils.GetGalakrondCardIdByClass(editedDeck.GetClass());
		if (editedDeck.GetCardIdCount(galakrondCardIdByClass, true, true) > 0)
		{
			tag = this.GetEmpowerTagByClass(editedDeck.GetClass());
		}
	}
}
this.SetupCollectionKeywordPanel(tag);
```
检测到 EMPOWER 后，非中立职业映射到职业专属 tag。编辑模式下检查加拉克隆卡牌存在性，存在则按套牌职业映射。最终调用 `SetupCollectionKeywordPanel`。

### TooltipPanelManager.cs — 对局中的代理映射（行：2003-2011）
```csharp
if (tag == GAME_TAG.EMPOWER && SceneMgr.Get().GetMode() == SceneMgr.Mode.GAMEPLAY)
{
	int controllerId6 = entityBase.GetControllerId();
	Player player5 = GameState.Get().GetPlayer(controllerId6);
	if (player5 != null && player5.HasTag(GAME_TAG.PROXY_GALAKROND))
	{
		Entity entity8 = GameState.Get().GetEntity(player5.GetTag(GAME_TAG.PROXY_GALAKROND));
		tag = this.GetEmpowerTagByClass(entity8.GetClass());
	}
}
```
对局中通过 PROXY_GALAKROND 代理实体获取职业进行映射。

### TooltipPanelManager.cs — `GetEmpowerTagByClass()`（行：2324-2341）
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
	case TAG_CLASS.SHAMAN:
		result = GAME_TAG.EMPOWER_SHAMAN;
		break;
	case TAG_CLASS.WARLOCK:
		result = GAME_TAG.EMPOWER_WARLOCK;
		break;
	case TAG_CLASS.WARRIOR:
		result = GAME_TAG.EMPOWER_WARRIOR;
		break;
	}
	return result;
}
```
职业→EMPOWER tag 映射表。未列出的职业回退到通用 EMPOWER。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EMPOWER_PRIEST | 1264 | 同一 GetEmpowerTagByClass 映射——祭司职业的"祈求"关键词 |
| EMPOWER_ROGUE | 1265 | 同一 GetEmpowerTagByClass 映射——潜行者职业的"祈求"关键词 |
| PROXY_GALAKROND | 1190 | 对局模式代理实体——用于获取职业以映射 EMPOWER tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 无 Empower 关键词 |
| 1 | 卡牌具有"祈求"关键词——tooltip 根据职业映射到对应 EMPOWER_* tag 显示描述文本 |
