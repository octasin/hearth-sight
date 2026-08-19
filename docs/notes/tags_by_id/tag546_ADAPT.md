# ADAPT (546)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 2 call sites | 🟡 部分可见
> `_query_dbf_tag.py` → 24 records (CARD_TAG 23 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 23 cards

## 机制

ADAPT 是炉石"进化"关键词（"勇闯安戈洛"版本引入）。打出带进化的卡牌时，从三个随机选项中选一个施加给指定随从（如+3攻击力、嘲讽、圣盾、风怒等）。此 tag 为布尔型标记，值为 1 表示该卡牌涉及进化选项。

客户端中 ADAPT 的消费代码全部在 `ChoiceCardMgr` 中——这是一个管理选项卡片视觉效果的组件。ADAPT 在两种场景中被引用：

1. **初始化阶段**：`Awake()` 方法遍历 tag 特定的选项特效数据，识别 ADAPT tag 并缓存其选项特效数据。

2. **运行时查询**：当需要决定选项卡牌的视觉效果时，通过 `HasReferencedTag(GAME_TAG.ADAPT)` 检查实体是否关联了进化选项，如果是则返回进化专用的选项特效。

值来源于 dbf——23 张进化选项卡牌全部标记为 isReferenceTag=1（作为引用 tag 而非卡牌自身属性），另有 1 条 KEYWORD_TEXT 定义进化关键词文本。

## 代码引用

### ChoiceCardMgr.cs — `Awake()` — 初始化进化特效数据（行：26）

```csharp
private void Awake()
{
	ChoiceCardMgr.s_instance = this;
	foreach (ChoiceCardMgr.TagSpecificChoiceEffect tagSpecificChoiceEffect in this.m_TagSpecificChoiceEffectData)
	{
		GAME_TAG tag = tagSpecificChoiceEffect.m_Tag;
		if (tag <= GAME_TAG.GEARS)
		{
			if (tag != GAME_TAG.ADAPT)
			{
				if (tag == GAME_TAG.GEARS)
				{
					if (tagSpecificChoiceEffect.m_ValueSpellMap.Count > 0)
					{
						this.m_GearsChoiceEffectData = tagSpecificChoiceEffect.m_ValueSpellMap[0].m_ChoiceEffectData;
					}
				}
			}
			else if (tagSpecificChoiceEffect.m_ValueSpellMap.Count > 0)
			{
				this.m_AdaptChoiceEffectData = tagSpecificChoiceEffect.m_ValueSpellMap[0].m_ChoiceEffectData;
			}
		}
```

初始化时遍历 tag 特定选项特效配置表——当发现配置的 tag 是 ADAPT 时，将对应的选项特效数据缓存到 `m_AdaptChoiceEffectData` 以供后续使用。

### ChoiceCardMgr.cs — 运行时选项特效查询（行：1645）

```csharp
	if (sourceCard.GetEntity().HasReferencedTag(GAME_TAG.ADAPT))
	{
		return this.m_AdaptChoiceEffectData;
	}
	if (sourceCard.GetEntity().HasTag(GAME_TAG.GEARS))
	{
		return this.m_GearsChoiceEffectData;
	}
```

当选项卡片管理器需要决定展示什么视觉效果时，检查实体是否通过 referenced tag 关联了 ADAPT——如果是则返回进化专用的选项特效数据（`m_AdaptChoiceEffectData`）。`HasReferencedTag` 检查的是实体被标记为引用关系（isReferenceTag=1）的 tag，而非实体自身的 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| GEARS | 1052 | ChoiceCardMgr 中同分支链——GEARS 是另一个使用 tag 特定选项特效的关键词，与 ADAPT 共享相同的选项特效分发架构 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非进化相关卡牌（默认） |
| 1 | 进化选项卡牌（isReferenceTag=1，作为其他卡牌的进化选项引用） |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 23 | 全部 tagValue=1 且 isReferenceTag=1——这些是进化选项卡牌（如+3攻击力、嘲讽、圣盾等），ADAPT 标记它们为进化选项池中的可选卡牌 |
| KEYWORD_TEXT | 1 | m_ID=34, m_name=GLOBAL_KEYWORD_ADAPT, m_noteDesc="Adapt"，用于卡牌文本中的进化关键词显示 |
