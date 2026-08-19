# SUPPRESS_SPELL_POWER_IN_TEXT (3986)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

抑制法术卡牌文本中的法强（Spell Power）加成显示。当法术实体拥有此 tag 时，卡牌描述文本中的伤害数值不会被法强加成所修改——文本保持原始数值，与游戏中实际造成的伤害（包含法强加成）可能不同。

在 `TextUtils.TransformCardText` 的两个重载（分别处理 `Entity` 直接调用和 `CardTextHistoryData` 历史调用）中，此 tag 使 `DamageBonus` 和 `DamageBonusDouble` 被置零，传入下游 `TransformCardTextImpl`（行 360-366）后，卡牌文本中 `$` 占位符的数值不再包含法强加成——最终显示原始伤害值。

推测用于那些设计上不希望法强数值在文本中动态变化的法术卡牌。`_query_card_tag.py` 返回 0 条记录，dbf 也无记录——当前数据中无卡牌静态携带此 tag，推测为纯运行时 tag，由服务端在特定条件下动态设置。

值的来源：此 tag 在客户端 4093 个 .cs 文件中仅被读取（HasTag），无 SetTag 调用；dbf 中无记录。写入方未在客户端代码中，推测由服务端根据卡牌设计在实体上设置。

### 生命周期

客户端代码仅读取此 tag（HasTag），设置时机无法从客户端确认。推测由服务端在实体创建时设置。

## 代码引用

### TextUtils.cs — `TransformCardText(Entity, string)`（行：118-122）

```csharp
public static string TransformCardText(Entity entity, string text)
{
	TextUtils.TransformCardTextParams transformCardTextParams = new TextUtils.TransformCardTextParams
	{
		DamageBonus = entity.GetDamageBonus(),
		DamageBonusDouble = entity.GetDamageBonusDouble(),
		HealingBonus = entity.GetHealingBonus(),
		HealingDouble = entity.GetHealingDouble(),
		AttackBonus = entity.GetAttackBonus(),
		ArmorBonus = entity.GetArmorBonus()
	};
	if (entity.IsSpell() && entity.HasTag(GAME_TAG.SUPPRESS_SPELL_POWER_IN_TEXT))
	{
		transformCardTextParams.DamageBonus = 0;
		transformCardTextParams.DamageBonusDouble = 0;
	}
	return TextUtils.TransformCardText(text, transformCardTextParams);
}
```

在获取实体的 DamageBonus/DamageBonusDouble 后，如果实体是法术且拥有此 tag，将这两个值强制置零后再传给文本转换。只影响显示文本，不影响实际伤害计算。

### TextUtils.cs — `TransformCardText(Entity, CardTextHistoryData, string)`（行：138-142）

```csharp
public static string TransformCardText(Entity entity, CardTextHistoryData historyData, string text)
{
	TextUtils.TransformCardTextParams transformCardTextParams = new TextUtils.TransformCardTextParams
	{
		DamageBonus = historyData.m_damageBonus,
		DamageBonusDouble = historyData.m_damageBonusDouble,
		HealingBonus = historyData.m_healingBonus,
		HealingDouble = historyData.m_healingDouble,
		AttackBonus = historyData.m_attackBonus,
		ArmorBonus = historyData.m_armorBonus
	};
	if (entity.IsSpell() && entity.HasTag(GAME_TAG.SUPPRESS_SPELL_POWER_IN_TEXT))
	{
		transformCardTextParams.DamageBonus = 0;
		transformCardTextParams.DamageBonusDouble = 0;
	}
	return TextUtils.TransformCardText(text, transformCardTextParams);
}
```

同样的逻辑应用于历史数据路径——在查看卡牌历史文本（如战斗日志）时，也抑制法强加成显示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLPOWER | 192 | 被抑制的加成来源——法术伤害提供的 DamageBonus |
| SPELLPOWER_DOUBLE | 356 | 被抑制的加成来源——DamageBonusDouble 来自法强翻倍效果 |

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 存在（HasTag = true） | 法术文本显示原始伤害值，不含法强加成 |
| 不存在（HasTag = false） | 法术文本正常显示动态伤害（含法强加成） |

仅对法术类型实体生效（`entity.IsSpell()` 为前提），dbf 无静态配置记录。
