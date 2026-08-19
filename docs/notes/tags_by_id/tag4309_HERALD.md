# HERALD (4309)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 22 条记录 (CARD_TAG.json 21 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` → 21 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

HERALD 是"信使"（Herald）关键词的标记 tag。游戏机制：召唤巨型随从（Colossal）的附属部位作为士兵，每使用 2 张信使卡牌升级一次这些士兵。

客户端消费代码在 TooltipPanelManager 中——当 mouseover 实体变更且 tag 为 HERALD 时，显示关键词 tooltip 面板。该代码通过读取玩家的 `HERALD_COLOSSAL_CLASS` tag 确定职业，按职业选择不同的描述文本（如潜行者对应 Sinestra、萨满对应 Al'Akir 等）。这是典型的 enum_only 模式——tag 被关键词提示系统识别用于 tooltip 渲染，但无 HasTag/GetTag 业务逻辑消费。

CARD_TAG 中 21 条记录值全为 1（其中 14 条直接 tag，7 条 isReferenceTag），说明此 tag 通过 dbf 静态配置在信使卡牌上。

## 代码引用

### TooltipPanelManager.cs — 关键词 tooltip 渲染（行：1809-1838）
```csharp
if (tag == GAME_TAG.HERALD)
{
	TAG_CLASS tag_CLASS = TAG_CLASS.INVALID;
	if (mode == SceneMgr.Mode.GAMEPLAY)
	{
		int controllerId4 = entityBase.GetControllerId();
		tag_CLASS = (TAG_CLASS)GameState.Get().GetPlayer(controllerId4).GetTag(GAME_TAG.HERALD_COLOSSAL_CLASS);
	}
	else
	{
		List<TAG_CLASS> collectionManagerClasses = CollectionManager.GetCollectionManagerClasses();
		if (collectionManagerClasses.Count == 1)
		{
			tag_CLASS = collectionManagerClasses[0];
		}
	}
	string keywordName6 = GameStrings.GetKeywordName(tag);
	string description5 = GameStrings.Format("GLOBAL_KEYWORD_HERALD_TEXT", Array.Empty<object>());
	if (tag_CLASS != TAG_CLASS.DEATHKNIGHT)
	{
		switch (tag_CLASS)
		{
		case TAG_CLASS.ROGUE:
			description5 = GameStrings.Format("GLOBAL_KEYWORD_HERALD_ROGUE_TEXT", Array.Empty<object>());
			break;
		case TAG_CLASS.SHAMAN:
			description5 = GameStrings.Format("GLOBAL_KEYWORD_HERALD_SHAMAN_TEXT", Array.Empty<object>());
			break;
		case TAG_CLASS.WARLOCK:
			description5 = GameStrings.Format("GLOBAL_KEYWORD_HERALD_WARLOCK_TEXT", Array.Empty<object>());
			break;
```
在对局模式中，从玩家实体读取 HERALD_COLOSSAL_CLASS tag 获取职业；非对局模式中通过 CollectionManager 获取当前职业。根据职业选择不同的 tooltip 描述文本（潜行者/Sinestra、萨满/Al'Akir、术士/Cho'gall、死亡骑士/Onyxia、恶魔猎手/Azshara、战士/Ragnaros），默认文本为通用描述。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HERALD_COLOSSAL_CLASS | 4534 | 信使巨型职业——TooltipPanelManager 读取此 tag 确定职业，驱动 tooltip 文本选择 |
| HERALD_COLOSSAL_AMOUNT | 4327 | 信使巨型数量——推测控制巨型随从附属部位的数量 |
| HERALD_COLOSSAL_PREMIUM | 4602 | 信使巨型品质——推测控制巨型随从附属部位的品质等级 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不是信使卡牌（默认） |
| 1 | 是信使卡牌——所有 21 条 CARD_TAG 记录均为 1 |

## dbf 数据

CARD_TAG 中 21 条记录，值全为 1。其中 14 条 isReferenceTag=0（直接配置），7 条 isReferenceTag=1（间接引用）。KEYWORD_TEXT 中有 1 条记录（m_ID=378），关键词文本键名 `GLOBAL_KEYWORD_HERALD`，英文 "Herald"，通用描述 "Summon your colossal's appendage as a soldier. Upgrade them every 2 Heralds."，另有 6 个职业特化描述（ROGUE/SHAMAN/WARLOCK/DEATH_KNIGHT/DEMON_HUNTER/WARRIOR）。
