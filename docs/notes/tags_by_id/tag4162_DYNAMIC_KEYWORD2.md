# DYNAMIC_KEYWORD2 (4162)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards
> 🔵 客户端可验证

## 机制

此 tag 与 DYNAMIC_KEYWORD1 (4161) 配对使用，机制完全相同——其值是一个 GAME_TAG ID，`DynamicKeywordCardTextBuilder` 读取它来获取对应关键词名称，插入卡牌描述文本的 `$2` 占位符位置。

具体流程与 DYNAMIC_KEYWORD1 共享同一段代码：
1. `BuildCardTextInHand` 或 `BuildText` 读取 `DYNAMIC_KEYWORD2` 的值
2. `BuildFormatedText` 中，若值不为 0，调用 `GameStrings.GetKeywordName((GAME_TAG)keyword2)` 获取关键词字符串
3. 将关键词字符串替换模板中的 `$2` 占位符
4. 若值为 0，`$2` 显示为空

`OnTagChange` 中 `tag - GAME_TAG.DYNAMIC_KEYWORD1 <= 1` 同时覆盖了 DYNAMIC_KEYWORD1 和 DYNAMIC_KEYWORD2（两者 ID 相邻），任一变即触发卡牌文本刷新。

`TooltipPanelManager` 中同样处理此 tag：当 tooltip tag 等于 `DYNAMIC_KEYWORD2` 存储的 tag ID 时，强制标记为引用 tag。

写入方未在客户端代码中，推测由 dbf 静态配置。

## 代码引用

代码与 DYNAMIC_KEYWORD1 (4161) 共享同一批文件和方法。以下仅标注 `DYNAMIC_KEYWORD2` 的读取点。

### DynamicKeywordCardTextBuilder.cs — `BuildCardTextInHand(EntityDef)`（行：15）

```csharp
public override string BuildCardTextInHand(EntityDef entityDef)
{
	return TextUtils.TransformCardText(DynamicKeywordCardTextBuilder.BuildFormatedText(entityDef.GetCardId(), entityDef.GetTag(GAME_TAG.DYNAMIC_KEYWORD1), entityDef.GetTag(GAME_TAG.DYNAMIC_KEYWORD2)), null);
}
```

### DynamicKeywordCardTextBuilder.cs — `BuildText(Entity)`（行：33）

```csharp
private static string BuildText(Entity entity)
{
	string text = DynamicKeywordCardTextBuilder.BuildFormatedText(entity.GetCardId(), entity.GetTag(GAME_TAG.DYNAMIC_KEYWORD1), entity.GetTag(GAME_TAG.DYNAMIC_KEYWORD2));
	return TextUtils.TransformCardText(entity, text);
}
```

### TooltipPanelManager.cs — 动态关键词 tooltip 引用标记（行：1468）

```csharp
if (tag == (GAME_TAG)entityInfo.GetTag(GAME_TAG.DYNAMIC_KEYWORD1) || tag == (GAME_TAG)entityInfo.GetTag(GAME_TAG.DYNAMIC_KEYWORD2))
{
	referenceTagValue = 1;
}
```

当 tooltip tag 等于 DYNAMIC_KEYWORD2 存储的 tag ID 时，标记 `referenceTagValue = 1`，使 tooltip 按"拥有此关键词"的方式展示。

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

`keyword2` 参数（即 `DYNAMIC_KEYWORD2` 的值）不为 0 时，被强转为 `GAME_TAG` 枚举后传给 `GetKeywordName`，结果作为 `$2` 的替换文本。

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

`tag - GAME_TAG.DYNAMIC_KEYWORD1 <= 1` 在 DYNAMIC_KEYWORD1 和 DYNAMIC_KEYWORD2 变化时都触发文本刷新。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DYNAMIC_KEYWORD1 | 4161 | 配对——同一卡牌文本模板的 `$1` 和 `$2` 分别由两者提供关键词名称 |
| TAUNT | 190 | 当前唯一卡牌（"Twisted Monstrosity"）的 `DYNAMIC_KEYWORD2` 值 = 190，即 TAUNT 的 tag ID |

## 值语义

**类型**：数值（GAME_TAG ID 引用）

| 值 | 含义 |
|----|------|
| 0 | 无动态关键词——`$2` 占位符输出空字符串 |
| 190 | 指向 TAUNT——关键词名称为"Taunt" |
| 其他 GAME_TAG ID | 指向对应 tag 的关键词名称 |

## dbf

CARD_TAG.json 中 1 条记录：cardId 123119（"Twisted Monstrosity"），值 = 190（TAUNT 的 tag ID）。该卡同时拥有 DYNAMIC_KEYWORD1 = 1211（ELUSIVE），两 tag 共同驱动此卡的双关键词动态文本。
