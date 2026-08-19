# HIDDEN_CHOICE_OVERRIDE (2946)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 3 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

HIDDEN_CHOICE_OVERRIDE 覆盖卡牌的"隐藏选择"（Hidden Choice）显示值。在 `HiddenChoiceCardTextBuilder` 的卡牌文本构建中，该 tag 的值优先于 HIDDEN_CHOICE tag——如果 HIDDEN_CHOICE_OVERRIDE 不为 0，则使用它的值作为 `GetCorrectSubstring()` 的索引；否则回退到 HIDDEN_CHOICE 的值。

三个文本构建方法中有相同的覆盖逻辑：
- `BuildCardTextInHand(Entity)` —— 手牌中的卡牌文本
- `BuildCardTextInHand(EntityDef)` —— 卡牌定义的文本（静态场景如收藏界面）
- `BuildCardTextInHistory(Entity)` —— 历史记录中的卡牌文本

语义上，HIDDEN_CHOICE 是从多项隐藏选项中选一项来显示的默认索引；HIDDEN_CHOICE_OVERRIDE 提供了一个额外的覆盖层——当需要临时改变显示选项时（如 power 脚本触发了效果变更），不修改原始 HIDDEN_CHOICE 而是设置这个 override tag。

dbf 中无此 tag 的记录，值为运行时动态设置。

### 值的来源

推测由服务端 power 脚本在需要覆盖隐藏选择显示时写入实体。写入方未在客户端代码中。

### 生命周期

在 `BuildCardTextInHand` / `BuildCardTextInHistory` 调用时被读取。值可能在对局中被动态修改（当触发覆盖效果时）。

## 代码引用

### HiddenChoiceCardTextBuilder.cs — `BuildCardTextInHand(Entity)`（行：22-27）

```csharp
public override string BuildCardTextInHand(Entity entity)
{
	string text = base.BuildCardTextInHand(entity);
	int tag = entity.GetTag(GAME_TAG.HIDDEN_CHOICE_OVERRIDE);
	return this.GetCorrectSubstring(text, (tag != 0) ? tag : entity.GetTag(GAME_TAG.HIDDEN_CHOICE));
}
```

**消费代码**：先读取 HIDDEN_CHOICE_OVERRIDE——如果不为 0，使用它作为 `GetCorrectSubstring()` 的索引；否则回退到 HIDDEN_CHOICE。`GetCorrectSubstring()` 从以换行符分隔的多选项文本中选择第 N 个选项。

### HiddenChoiceCardTextBuilder.cs — `BuildCardTextInHand(EntityDef)`（行：30-35）

```csharp
public override string BuildCardTextInHand(EntityDef entityDef)
{
	string text = base.BuildCardTextInHand(entityDef);
	int tag = entityDef.GetTag(GAME_TAG.HIDDEN_CHOICE_OVERRIDE);
	return this.GetCorrectSubstring(text, (tag != 0) ? tag : entityDef.GetTag(GAME_TAG.HIDDEN_CHOICE));
}
```

**消费代码**：EntityDef 版本的覆盖逻辑与 Entity 版本完全一致。用于卡牌定义级别的文本构建（如收藏界面）。

### HiddenChoiceCardTextBuilder.cs — `BuildCardTextInHistory(Entity)`（行：38-43）

```csharp
public override string BuildCardTextInHistory(Entity entity)
{
	string text = base.BuildCardTextInHistory(entity);
	int tag = entity.GetTag(GAME_TAG.HIDDEN_CHOICE_OVERRIDE);
	return this.GetCorrectSubstring(text, (tag != 0) ? tag : entity.GetTag(GAME_TAG.HIDDEN_CHOICE));
}
```

**消费代码**：历史记录版本的覆盖逻辑，与前两者一致。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HIDDEN_CHOICE | 813 | 默认的隐藏选择索引——当 HIDDEN_CHOICE_OVERRIDE 为 0 时回退到 HIDDEN_CHOICE 的值。两者通过 `(tag != 0) ? tag : HIDDEN_CHOICE` 三元逻辑关联 |

## 值语义

**类型**：整数（索引用）

| 值 | 含义 |
|----|------|
| 0 | 无覆盖——使用 HIDDEN_CHOICE 的默认值 |
| >0 | 覆盖隐藏选择索引——`GetCorrectSubstring()` 选择多选项文本中的第 N 项 |
