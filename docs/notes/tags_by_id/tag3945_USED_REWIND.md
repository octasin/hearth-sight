# USED_REWIND (3945)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 3 records (CARD_TAG) | `_query_card_tag.py` → 3 cards
> 可见性：🔵 客户端可验证（GetTag）

## 机制

标记一个实体是否已经使用过"倒带"（Rewind）能力。这是一个运行时状态计数器，用于控制卡牌文本的显示——当 tag 值 > 0 时，卡牌描述文本中的 `<b>Rewind</b>` 关键词会被移除，以反映倒带已被消耗的事实。

在卡牌文本系统 `RewindMechanicCardTextBuilder` 中读取此 tag：原始卡牌文本包含 `<b>Rewind</b>` 标记（表示该卡牌具有倒带能力），但一旦玩家使用了倒带能力，服务端更新此 tag 值，客户端在渲染卡牌文本时剥离该标记。

此 tag 还在 `OnTagChange` 中触发 UI 文本组件更新——当 tag 值变化时（tag == 3945），对应卡牌的 Actor 文本组件被刷新。

值的来源：3 张卡牌在 dbf 中配置了此 tag（cardId: 120646, 120982, 120983），tagValue 分别为 0, 1, 2。写入方由服务端在倒带能力被使用时更新。

### 生命周期

初始值由 dbf 设定（通常为 0）。当玩家使用倒带能力后，服务端更新此值为正整数。对局中递增，标记已使用的倒带次数。

## 代码引用

### RewindMechanicCardTextBuilder.cs — `BuildText()`（行：25-33）

```csharp
private string BuildText(Entity entity)
{
	string text = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
	if (entity.GetTag(GAME_TAG.USED_REWIND) > 0)
	{
		text = text.Replace("<b>Rewind</b>", "");
	}
	string text2 = TextUtils.TryFormat(text, Array.Empty<object>());
	return TextUtils.TransformCardText(entity, text2);
}
```

核心逻辑：获取原始卡牌文本后，检查 USED_REWIND 值是否 > 0。如果已使用过倒带，从文本中移除 `<b>Rewind</b>` 标记，使卡牌不再显示倒带关键词。

### RewindMechanicCardTextBuilder.cs — `OnTagChange()`（行：37-42）

```csharp
public override void OnTagChange(Card card, TagDelta tagChange)
{
	if (tagChange.tag == 3945 && card != null && card.GetActor() != null)
	{
		card.GetActor().UpdateTextComponents();
	}
}
```

监听 tag 变化：当 USED_REWIND (3945) 的值改变时，刷新卡牌 Actor 的文本组件，使文本变化即时反映到 UI。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| REWIND | 3934 | 配对使用——REWIND 标记实体是否拥有倒带能力；USED_REWIND 标记已使用的倒带次数 |

## 值语义

**类型**：数值（计数器）

| 值 | 含义 |
|----|------|
| 0 | 尚未使用倒带能力——卡牌文本显示 `<b>Rewind</b>` |
| 1 | 已使用 1 次倒带——`<b>Rewind</b>` 标记移除 |
| 2 | 已使用 2 次倒带——标记移除 |

dbf 记录：3 张卡牌，值分别为 0, 1, 2。
