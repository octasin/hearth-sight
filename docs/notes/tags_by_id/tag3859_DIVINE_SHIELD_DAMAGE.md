# DIVINE_SHIELD_DAMAGE (3859)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 5 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

DIVINE_SHIELD_DAMAGE 是追踪圣盾所吸收的伤害量的数值型 tag。与 DIVINE_SHIELD tag 配合使用——DIVINE_SHIELD 表示圣盾的层数（0=无，1=单层，2+ = 多层），DIVINE_SHIELD_DAMAGE 记录当前层受到的伤害计数。

在 Actor 的圣盾特效更新逻辑中，此 tag 用于驱动三种视觉状态：
1. **Damage = 0 且 Shield > 1**：触发"DivineShieldDamage0"特效（无伤状态）
2. **Damage = 1 且 Shield > 1**：触发"DivineShieldDamage1"特效（轻伤状态）
3. **Damage = 2 且 Shield > 2**：触发"DivineShieldDamage2"特效（重伤状态）

当伤害值等于圣盾值（`DAMAGE == SHIELD`）时，关闭 empowered divine shield 状态（`m_lastDivineShieldEmpowered = false`），表示圣盾即将被击破或进入下一层。

### 值的来源

推测由服务端在圣盾吸收伤害时更新。dbf 无记录。

### 生命周期

客户端仅读取。推测随伤害事件递增，圣盾层变化时重置。

## 代码引用

### Actor.cs — 圣盾特效状态机（行 5710-5749）

```csharp
if (tagChanged == GAME_TAG.DIVINE_SHIELD_DAMAGE && newValue == entity.GetTag(GAME_TAG.DIVINE_SHIELD))
{
	this.m_lastDivineShieldEmpowered = false;
}
// ...
if (tagChanged == GAME_TAG.DIVINE_SHIELD_DAMAGE && newValue == 0 && entity.GetTag(GAME_TAG.DIVINE_SHIELD) > 1)
{
	component.SendEvent("DivineShieldDamage0");
	return;
}
if (tagChanged == GAME_TAG.DIVINE_SHIELD_DAMAGE && newValue == 1 && entity.GetTag(GAME_TAG.DIVINE_SHIELD) > 1)
{
	component.SendEvent("DivineShieldDamage1");
	return;
}
if (tagChanged == GAME_TAG.DIVINE_SHIELD_DAMAGE && newValue == 2 && entity.GetTag(GAME_TAG.DIVINE_SHIELD) > 2)
{
	component.SendEvent("DivineShieldDamage2");
```

当 DIVINE_SHIELD_DAMAGE 变化时，根据伤害值和圣盾层数发送不同的 PlayMaker 事件驱动视觉特效。伤害=圣盾时关闭 empowered 状态。

### Entity.cs — OnTagChanged 分支（行 1149）

```csharp
if (tag != GAME_TAG.DIVINE_SHIELD_DAMAGE)
{
	if (tag != GAME_TAG.ADDITIONAL_HERO_POWER_ENTITY_1)
	{
		return;
	}
```

在 OnTagChanged 处理链中，DIVINE_SHIELD_DAMAGE 出现在与 ADDITIONAL_HERO_POWER_ENTITY_1 相邻的分支中。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DIVINE_SHIELD | 194 | 配对使用——伤害值与圣盾层数比较，决定视觉状态 |
| ADDITIONAL_HERO_POWER_ENTITY_1 | 4029 | OnTagChanged 分支中相邻 |

## 值语义

**类型**：数值（计数器）

| 值 | 含义 |
|----|------|
| 0 | 圣盾未受伤害 |
| 1 | 圣盾受到 1 点伤害（轻伤） |
| 2 | 圣盾受到 2 点伤害（重伤） |
| >2 | 更多伤害——对应更深层圣盾状态 |

## dbf

无记录。值为运行时动态计数。
