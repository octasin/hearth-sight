# HAMUUL_ACTIVE (4167)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 是 Hamuul Runetotem 效果的启用标记，用于控制 Nature Imbue 计数器 UI 的显示。当一个玩家的英雄技能被 Hamuul 强化后，此 tag 被设置在玩家（controller）身上。

客户端在两个位置检查此 tag：
1. **BigCard 展示**：当英雄技能以放大视图展示时，若拥有者有此 tag，激活力一个专门的 Imbue 计数器法术特效（`HAMUUL_IMBUE_COUNTER`），在英雄技能卡上叠加显示
2. **Imbue 计数器 UI**：`HamuulImbueCounter` 组件的 `Update()` 方法中，先检查 controller 是否有此 tag——没有则直接返回不显示计数器；有则继续读取 `IMBUE_SUB_COUNTER` 的值来填充计数器文本

写入方未在客户端代码中。推测此 tag 由服务端在 Hamuul Runetotem 的战吼/光环效果生效时设置到玩家实体上。

## 代码引用

### BigCard.cs — 英雄技能放大视图显示 Imbue 计数器（行：1362）

```csharp
if (entity != null && entity.IsHeroPower())
{
	if (entity.GetAlternateCost() == TAG_CARD_ALTERNATE_COST.CORPSES)
	{
		bigCardActor.ActivateSpellBirthState(SpellType.COST_CORPSES);
	}
	Player controller = entity.GetController();
	if (controller != null && controller.HasTag(GAME_TAG.HAMUUL_ACTIVE))
	{
		Spell spell = bigCardActor.ActivateSpellBirthState(SpellType.HAMUUL_IMBUE_COUNTER);
		if (spell != null)
		{
			spell.SetSource(bigCardActor.GetCard().gameObject);
		}
	}
}
```

在英雄技能的 BigCard 视图中，检查 controller 是否有 `HAMUUL_ACTIVE`。有则激活 `HAMUUL_IMBUE_COUNTER` 法术特效来显示 Imbue 计数器层叠在技能卡上。

### HamuulImbueCounter.cs — `Update()`（行：26-34）

```csharp
Player controller = entity.GetController();
if (controller == null || !controller.HasTag(GAME_TAG.HAMUUL_ACTIVE))
{
	return;
}
if (sourceCard.GetActor().gameObject.GetComponentInParent(typeof(HistoryCard)) != null)
{
	return;
}
int tag = controller.GetTag(GAME_TAG.IMBUE_SUB_COUNTER);
this.m_natureImbueText.gameObject.SetActive(true);
this.m_natureImbueText.Text = GameStrings.Format("GAMEPLAY_HERO_POWER_NATURE_IMBUE", new object[]
{
	tag.ToString()
});
```

`HamuulImbueCounter` 的每帧更新逻辑：先检查 controller 的 `HAMUUL_ACTIVE`，为 false 时直接返回不显示计数器。注意在历史卡牌视图中也跳过（避免在历史面板中显示计数器）。通过后读取 `IMBUE_SUB_COUNTER` 的值，代入格式化字符串 `GAMEPLAY_HERO_POWER_NATURE_IMBUE` 显示 Nature Imbue 次数。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| IMBUE_SUB_COUNTER | 4168 | `HamuulImbueCounter` 在确认 `HAMUUL_ACTIVE` 后读取此 tag 作为计数器值显示 |

## 值语义

**类型**：布尔（有/无标记）

| 值 | 含义 |
|----|------|
| 不存在或 0 | Hamuul 效果未激活——不显示 Imbue 计数器 |
| 1 | Hamuul 效果激活——英雄技能展示 Imbue 计数器 |

代码仅使用 `HasTag` 检查，不读取具体值。值的写入方未在客户端代码中。

## dbf

无 dbf 记录——纯运行时 tag，由服务端在对局中设置。
