# OVERKILL (923)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 32 records (CARD_TAG.json, KEYWORD_TEXT.json, SUBSET_RULE.json) | `_query_card_tag.py` → 30 cards

## 机制

OVERKILL（超杀）是炉石的关键词能力：具有超杀的随从在造成过量伤害（伤害值超过目标当前生命值）时触发额外效果。

此 tag 在客户端有两个消费场景：
1. **属性查询**：`EntityBase.HasOverKill()` 通过 `HasTag(GAME_TAG.OVERKILL)` 判断实体是否具有超杀能力。
2. **附魔检查**：`Entity.DoEnchantmentsHaveOverKill()` 遍历实体的附魔（attachments），检查其中是否有附魔带有 OVERKILL tag——这意味着超杀也可以作为附魔赋予非超杀随从。
3. **法术触发类型选择**：在 `EntityBase` 和 `Entity` 的触发类型选择逻辑中，`HasOverKill()` 返回 true 时触发 `SpellType.OVERKILL` 视觉特效。

此 tag 在 CARD_TAG 中记录了 30 张卡牌（全部 value=1，布尔型），其中 28 条标记为 `isPowerKeywordTag`（游戏内关键词）。在 KEYWORD_TEXT 中有 `GLOBAL_KEYWORD_OVERKILL` / `GLOBAL_KEYWORD_OVERKILL_TEXT` 的本地化文本键。SUBSET_RULE 中有一条规则（subsetId 1460）将其作为卡牌子集筛选条件。

### 值的来源

主要来自 dbf 静态配置（CARD_TAG），卡牌设计时直接赋予。KEYWORD_TEXT 提供本地化文本键。运行时也可通过附魔动态赋予（`DoEnchantmentsHaveOverKill` 检查附魔中的 OVERKILL tag）。

### 生命周期

卡牌设计时静态赋予；对局中附魔可动态添加 OVERKILL tag（如法术效果赋予某随从超杀能力）。客户端在触发选择时读取此 tag 以确定显示超杀视觉特效。

## 代码引用

### EntityBase.cs — `HasOverKill()`（行：238）

实体属性查询方法，直接读取 tag。

```csharp
public bool HasOverKill()
{
	return this.HasTag(GAME_TAG.OVERKILL);
}
```

### EntityBase.cs — 触发类型选择（行：1386）

在 `GetKeywordSpellType()` 逻辑中，超杀与激励、法术迸发、暴怒、复仇等并列，决定触发时显示的视觉特效类型。

```csharp
if (this.HasInspire())
{
	return SpellType.INSPIRE;
}
if (this.HasOverKill())
{
	return SpellType.OVERKILL;
}
if (flag)
{
	return SpellType.SPELLBURST;
}
if (this.HasFrenzy())
{
	return SpellType.FRENZY;
}
if (this.HasAvenge())
{
	return SpellType.TRIGGER;
}
```

### Entity.cs — `DoEnchantmentsHaveOverKill()`（行：2413）

遍历附魔检查是否有 OVERKILL tag——使非超杀随从可通过附魔获得超杀触发。

```csharp
public bool DoEnchantmentsHaveOverKill()
{
	using (List<global::Entity>.Enumerator enumerator = this.m_attachments.GetEnumerator())
	{
		while (enumerator.MoveNext())
		{
			if (enumerator.Current.HasTag(GAME_TAG.OVERKILL))
			{
				return true;
			}
		}
	}
	return false;
}
```

### Entity.cs — 组合触发类型选择（行：3643）

类似 EntityBase 中的逻辑，但额外组合了自身 HasOverKill 和附魔检查结果。

```csharp
if (base.HasOverKill() || this.DoEnchantmentsHaveOverKill())
{
	return SpellType.OVERKILL;
}
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLBURST | 1427 | 同为触发类关键词——在同一个触发类型选择逻辑中与 OVERKILL 并列 |
| FRENZY | 1637 | 同为触发类关键词——在同一个触发类型选择逻辑中与 OVERKILL 并列 |
| INSPIRE | 403 | 同为触发类关键词——在同一个触发类型选择逻辑中与 OVERKILL 并列 |
| AVENGE | 2129 | 同为触发类关键词——在同一个触发类型选择逻辑中与 OVERKILL 并列 |
| NON_KEYWORD_SPELLBURST | 2672 | 与 SPELLBURST 搭配检查（`HasTag(SPELLBURST) || HasTag(NON_KEYWORD_SPELLBURST)`），OVERKILL 的附魔检查模式类似 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不具有超杀能力 |
| 1 | 具有超杀能力——造成过量伤害时触发额外效果 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 30 | 全部 value=1（布尔开启）；28 条 isPowerKeywordTag，2 条 isReferenceTag |
| KEYWORD_TEXT | 1 | 关键词文本键 `GLOBAL_KEYWORD_OVERKILL` → `GLOBAL_KEYWORD_OVERKILL_TEXT` |
| SUBSET_RULE | 1 | subsetId 1460，规则类型 1，按 tagId=923 筛选 |
