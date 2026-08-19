# DYNAMIC_KEYWORD1 (4161)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards
> 🔵 客户端可验证

## 机制

此 tag 的值本身是一个 GAME_TAG ID。`DynamicKeywordCardTextBuilder` 读取此 tag 的值，将其作为 GAME_TAG 枚举去查询对应的关键词名称，然后插入卡牌描述文本的 `$1` 占位符位置。这实现了"动态关键词"机制——卡牌文本中的关键词名称不是硬编码字符串，而是由 tag 值在运行时决定。

具体流程：
1. `BuildCardTextInHand` 或 `BuildText` 被调用时，读取 `DYNAMIC_KEYWORD1` 的值
2. `BuildFormatedText` 中，若值不为 0，调用 `GameStrings.GetKeywordName((GAME_TAG)keyword1)` 获取该 tag 对应的关键词字符串
3. 将关键词字符串和原始卡牌文本模板一起传入 `TextUtils.TryFormat`，替换 `$1`
4. 若值为 0，则关键词为空字符串，`$1` 显示为空

`OnTagChange` 中监听了 `DYNAMIC_KEYWORD1` 和 `DYNAMIC_KEYWORD2` 的变更：当这两个 tag 任一变化时，触发卡牌文本组件刷新，确保关键词文本实时更新。

在 `TooltipPanelManager` 中，当检查一个 tooltip tag 是否为引用 tag 时，如果该 tag 与 `DYNAMIC_KEYWORD1` 存储的 tag ID 相同，则强制设置 `referenceTagValue = 1`——这意味着卡片通过此动态关键词机制"拥有"了对应的关键词。

写入方未在客户端代码中，推测由 dbf 静态配置或服务端运行时设置。

## 代码引用

### DynamicKeywordCardTextBuilder.cs — `BuildCardTextInHand(EntityDef)`（行：15）

```csharp
public override string BuildCardTextInHand(EntityDef entityDef)
{
	return TextUtils.TransformCardText(DynamicKeywordCardTextBuilder.BuildFormatedText(entityDef.GetCardId(), entityDef.GetTag(GAME_TAG.DYNAMIC_KEYWORD1), entityDef.GetTag(GAME_TAG.DYNAMIC_KEYWORD2)), null);
}
```

从 EntityDef 读取 `DYNAMIC_KEYWORD1` 和 `DYNAMIC_KEYWORD2`，传入 `BuildFormatedText` 构建卡牌手牌文本。此重载用于卡牌收藏/预览等非对局场景。

### DynamicKeywordCardTextBuilder.cs — `BuildText(Entity)`（行：33）

```csharp
private static string BuildText(Entity entity)
{
	string text = DynamicKeywordCardTextBuilder.BuildFormatedText(entity.GetCardId(), entity.GetTag(GAME_TAG.DYNAMIC_KEYWORD1), entity.GetTag(GAME_TAG.DYNAMIC_KEYWORD2));
	return TextUtils.TransformCardText(entity, text);
}
```

对局中从 Entity 读取 tag 值，传入 `BuildFormatedText` 后通过 `TransformCardText` 做实体级别的文本变换。

### DynamicKeywordCardTextBuilder.cs — `BuildFormatedText()`（行：38-56）

```csharp
private static string BuildFormatedText(string cardID, int keyword1, int keyword2)
{
	string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(cardID);
	string text = string.Empty;
	string text2 = string.Empty;
	if (keyword1 != 0)
	{
		text = GameStrings.GetKeywordName((GAME_TAG)keyword1);
	}
	if (keyword2 != 0)
	{
		text2 = GameStrings.GetKeywordName((GAME_TAG)keyword2);
	}
	return TextUtils.TryFormat(rawCardTextInHand, new object[]
	{
		text,
		text2
	});
}
```

核心格式化方法。将 `DYNAMIC_KEYWORD1` 的值（int）强转为 `GAME_TAG` 枚举，调用 `GameStrings.GetKeywordName` 获取该 tag 的关键词名称字符串。值为 0 时跳过查询，对应位置输出空字符串。

### DynamicKeywordCardTextBuilder.cs — `OnTagChange()`（行：62-68）

```csharp
public override void OnTagChange(Card card, TagDelta tagChange)
{
	GAME_TAG tag = (GAME_TAG)tagChange.tag;
	if (tag - GAME_TAG.DYNAMIC_KEYWORD1 <= 1)
	{
		if (card != null && card.GetActor() != null)
		{
			card.GetActor().UpdateTextComponents();
			return;
		}
	}
	else
	{
		base.OnTagChange(card, tagChange);
	}
}
```

监听 tag 变更。`tag - GAME_TAG.DYNAMIC_KEYWORD1 <= 1` 覆盖了 `DYNAMIC_KEYWORD1`（差 0）和 `DYNAMIC_KEYWORD2`（差 1）两个 tag。当它们变化时，触发卡牌文本组件刷新。

### TooltipPanelManager.cs — 动态关键词的 tooltip 引用处理（行：1468）

```csharp
if (tag == (GAME_TAG)entityInfo.GetTag(GAME_TAG.DYNAMIC_KEYWORD1) || tag == (GAME_TAG)entityInfo.GetTag(GAME_TAG.DYNAMIC_KEYWORD2))
{
	referenceTagValue = 1;
}
```

在构建关键词 tooltip 时，检查当前 tooltip tag 是否等于 `DYNAMIC_KEYWORD1` 或 `DYNAMIC_KEYWORD2` 存储的 tag ID。若匹配，将该 tag 标记为引用 tag（`referenceTagValue = 1`），使 tooltip 按"拥有此关键词"的方式展示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DYNAMIC_KEYWORD2 | 4162 | 同机制——存储第二个动态关键词的 tag ID，对应 `$2` 占位符 |
| ELUSIVE | 1211 | 当前唯一卡牌（"Twisted Monstrosity"）的 `DYNAMIC_KEYWORD1` 值 = 1211，即 ELUSIVE 的 tag ID |

## 值语义

**类型**：数值（GAME_TAG ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无动态关键词——`$1` 占位符输出空字符串 |
| 1211 | 指向 ELUSIVE——关键词名称为"Elusive" |
| 其他 GAME_TAG ID | 指向对应 tag 的关键词名称 |

该值应始终为 0 或某个有效的 GAME_TAG ID。存储无效 tag ID 时，`GetKeywordName` 的行为未在客户端代码中明确——推测返回空或默认字符串。

## dbf

CARD_TAG.json 中 1 条记录：cardId 123119（"Twisted Monstrosity"），值 = 1211（ELUSIVE 的 tag ID）。通过 dbf 静态配置该卡使用 ELUSIVE 作为其动态关键词。
