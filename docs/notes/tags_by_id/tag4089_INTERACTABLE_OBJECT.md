# INTERACTABLE_OBJECT (4089)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards
> 🔵 客户端可验证

## 机制

此 tag 标记一个实体为"可交互对象"——玩家可以点击触发效果的游戏对象（如地标、传送门等）。客户端在三个层面消费此 tag：

1. **视觉层**：Actor 读取 tag 值作为索引，选择对应的发光特效（spell type）。值为 0 时无发光，值 1 时使用 UNDERFEL 系列特效。
2. **分类层**：EntityBase 提供 `IsInteractableObject()` 便捷方法，内部通过检查此 tag 值是否为非零来判断。
3. **交互层**：InputManager 在玩家点击实体时，若实体有此 tag，进入"反向目标模式"（Reverse Target Mode）——即先选目标再确认，而非先确认再选目标。

值的写入方未在客户端代码中，推测由服务端或 dbf 静态配置。从代码看该值在对局中不变——仅在渲染和输入处理时读取。

## 代码引用

### EntityBase.cs — `IsInteractableObject()`（行：436）

```csharp
public bool IsInteractableObject()
{
	return this.GetTag(GAME_TAG.INTERACTABLE_OBJECT) != 0;
}
```

将 tag 值非零作为实体是否为可交互对象的判定条件。此方法在 Actor.cs 的发光逻辑中被调用。

### Actor.cs — `UpdateInteractableObjectGlow()`（行：5321）

```csharp
Entity entity = card.GetEntity();
if (entity == null || entity.GetController() == null || !entity.IsInteractableObject())
{
	return SpellType.NONE;
}
SpellType[] array = new SpellType[]
{
	SpellType.NONE,
	SpellType.UNDERFEL_PORTAL_GLOW
};
int tag = entity.GetTag(GAME_TAG.INTERACTABLE_OBJECT);
if (tag >= array.Length)
{
	Debug.LogWarning(string.Format("Actor.UpdateInteractableObjectGlow(): unexpected spellTypeIndex {0}", tag));
	return SpellType.NONE;
}
return array[tag];
```

读取 tag 值作为索引，从预定义的 SpellType 数组中选择发光特效。值 0 = NONE，值 1 = UNDERFEL_PORTAL_GLOW。

### Actor.cs — `GetInteractableObjectCardGlowSpellType()`（行：5348）

```csharp
Entity entity = card.GetEntity();
if (entity == null || entity.GetController() == null || !entity.IsInteractableObject())
{
	return SpellType.NONE;
}
SpellType[] array = new SpellType[]
{
	SpellType.NONE,
	SpellType.UNDERFEL_CARD_GLOW
};
int tag = entity.GetTag(GAME_TAG.INTERACTABLE_OBJECT);
if (tag >= array.Length)
{
	Debug.LogWarning(string.Format("Actor.GetInteractableObjectCardGlowSpell(): unexpected spellTypeIndex {0}", tag));
	return SpellType.NONE;
}
return array[tag];
```

与上一方法模式相同，选择卡牌本身的发光特效（而非传送门发光）。值 1 时使用 UNDERFEL_CARD_GLOW。

### InputManager.cs — 点击交互对象时进入反向目标模式（行：3971）

```csharp
else if (entity.HasTag(GAME_TAG.INTERACTABLE_OBJECT))
{
	this.EnterOptionReverseTargetMode(entity);
}
else
{
	this.EnterOptionTargetMode(entity);
}
```

当玩家点击带有此 tag 的实体时，进入反向目标模式而非普通目标模式。这是交互对象独特的输入行为——先选目标再执行，区别于普通随从的先点击再选目标。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| INTERACTABLE_OBJECT_COST | 4090 | 存储可交互对象的法力消耗值，在显示卡牌费用时覆盖默认消耗显示 |

## 值语义

**类型**：数值（用作枚举索引）

| 值 | 含义 |
|----|------|
| 0 | 非可交互对象（或有此 tag 但值为 0） |
| 1 | 可交互对象，使用 UNDERFEL 系列发光特效 |

目前仅观察到值 0 和 1。若未来新增更多交互对象类型，可能扩展为更大的值来映射不同特效。

## dbf

CARD_TAG.json 中 1 条记录：cardId 120968（"Underfel Rift"），值 = 1。该卡同时拥有 INTERACTABLE_OBJECT_COST (4090) 且值为 0。tag 值通过 dbf 静态配置。
