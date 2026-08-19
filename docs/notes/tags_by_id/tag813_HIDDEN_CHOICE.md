# HIDDEN_CHOICE (813)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 5 call sites
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

HIDDEN_CHOICE 是"隐藏选择"机制的核心 tag。拥有此 tag 的卡牌在打出时向对手展示多个选项但隐藏具体选择，对手无法看到玩家实际选择了哪个选项。

客户端三处消费：(1) `HiddenChoiceCardTextBuilder` 用此 tag 的值作为索引，从 `@` 分隔的卡牌文本模板中选取对应的片段显示——优先级: HIDDEN_CHOICE_OVERRIDE (2946) > HIDDEN_CHOICE；(2) `HiddenEntityCardTextBuilder` 用此 tag 的值作为卡牌 DB ID，查找对应实体定义并将卡名动态插入文本；(3) `Entity.cs` 中为特定卡牌（ETC_387t）提供自定义任务进度条——值 1→进度 2，值 2→进度 4。

dbf 中无 CARD_TAG 记录——此 tag 为纯运行时 tag，由服务端在玩家做出隐藏选择后动态写入。

## 代码引用

### HiddenChoiceCardTextBuilder.cs — 文本片段选择（行：26, 34, 42）
```csharp
// BuildCardTextInHand(Entity entity)
int tag = entity.GetTag(GAME_TAG.HIDDEN_CHOICE_OVERRIDE);
return this.GetCorrectSubstring(text, (tag != 0) ? tag : entity.GetTag(GAME_TAG.HIDDEN_CHOICE));

// BuildCardTextInHand(EntityDef entityDef)
int tag = entityDef.GetTag(GAME_TAG.HIDDEN_CHOICE_OVERRIDE);
return this.GetCorrectSubstring(text, (tag != 0) ? tag : entityDef.GetTag(GAME_TAG.HIDDEN_CHOICE));

// BuildCardTextInHistory(Entity entity)
int tag = entity.GetTag(GAME_TAG.HIDDEN_CHOICE_OVERRIDE);
return this.GetCorrectSubstring(text, (tag != 0) ? tag : entity.GetTag(GAME_TAG.HIDDEN_CHOICE));
```
三个重载方法模式相同：优先读 HIDDEN_CHOICE_OVERRIDE，非零则用覆盖值，否则读 HIDDEN_CHOICE。将值作为索引传入 `GetCorrectSubstring()`，从 `@` 分隔的文本模板中选取对应片段。`BuildCardTextInHand` 控制手牌描述文本，`BuildCardTextInHistory` 控制历史记录文本。

### HiddenEntityCardTextBuilder.cs — 实体引用查找（行：11-22）
```csharp
int tag = entity.GetTag(GAME_TAG.HIDDEN_CHOICE);
if (tag > 0 && array.Length > 1)
{
	EntityDef entityDef = DefLoader.Get().GetEntityDef(tag, true);
	if (entityDef != null && entityDef.HasValidDisplayName())
	{
		text = TextUtils.TryFormat(array[1], new object[]
		{
			CardTextBuilder.GetRawCardName(entityDef)
		});
	}
}
```
将 HIDDEN_CHOICE 值作为卡牌 DB ID，通过 `DefLoader.GetEntityDef(tag)` 查找对应实体定义，获取其卡牌名称动态插入文本的 `{0}` 占位符位置。

### Entity.cs — 自定义任务进度条（行：1656-1667）
```csharp
int tag = base.GetTag(GAME_TAG.HIDDEN_CHOICE);
if (tag == 1)
{
	num = 2;
}
else if (tag == 2)
{
	num = 4;
}
```
在 `GetCustomObjectiveBannerText()` 中，针对卡牌 ETC_387t，将 HIDDEN_CHOICE 值映射为任务进度总数：1→2，2→4。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDDEN_CHOICE_OVERRIDE | 2946 | 隐藏选择覆写——优先级高于 HIDDEN_CHOICE，非零时覆盖 HIDDEN_CHOICE 的值用于文本选择 |

## 值语义

**类型**：整数（多用途——不同上下文语义不同）

| 上下文 | 值含义 |
|--------|--------|
| HiddenChoiceCardTextBuilder | 文本片段索引（0/1/2...对应 @ 分隔的第 N 个文本片段） |
| HiddenEntityCardTextBuilder | 卡牌 DB ID（值 > 0 时作为 `GetEntityDef(tag)` 参数查找卡牌） |
| Entity.cs (ETC_387t) | 选项类型（1→进度 2, 2→进度 4） |
