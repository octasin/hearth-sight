# CURRENT_TEMP_SPELLPOWER_ARCANE (2250)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

CURRENT_TEMP_SPELLPOWER_ARCANE 存储奥术（Arcane）法术派系的临时法术强度加成。它是 CURRENT_TEMP_SPELLPOWER_* 系列 tag 之一，覆盖所有法术派系。与 CURRENT_SPELLPOWER_* 系列的常驻法强不同，临时法强是增益效果带来的额外加成。

客户端在 Player 类中两处消费：
1. **`IsSpellpowerTemporary()`**：累加临时法强到临时基础法强（CURRENT_TEMP_SPELLPOWER_BASE），用于判断某派系的法强是否包含临时成分
2. **法术伤害计算**：读取临时法强值并乘以特定因子加到该派系的总法强中

OnTagChanged 处理器中有 CURRENT_TEMP_SPELLPOWER 范围内的 tag 变更监听 -- 当临时法强变化时触发 UI 刷新。

## 代码引用

### Player.cs -- `IsSpellpowerTemporary()` (行: 183)

```csharp
		switch (spellSchool)
		{
		case TAG_SPELL_SCHOOL.ARCANE:
			num += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_ARCANE);
			num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_ARCANE);
			break;
		case TAG_SPELL_SCHOOL.FIRE:
			num += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_FIRE);
			num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_FIRE);
			break;
```

读取 CURRENT_SPELLPOWER_ARCANE 和 CURRENT_TEMP_SPELLPOWER_ARCANE，分别累加到常驻法强（num）和临时法强（num2）中。

### Player.cs -- 法术伤害计算 (行: 230)

```csharp
		case TAG_SPELL_SCHOOL.ARCANE:
			num2 += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_ARCANE);
			num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_ARCANE) * num;
			break;
```

读取临时奥术法强并乘以因子 `num` 后加到派系总法强中 -- 临时法强可能受倍增效果影响。

### Player.cs -- OnTagChanged 范围检查 (行: 1675)

```csharp
			if (tag - GAME_TAG.CURRENT_TEMP_SPELLPOWER_ARCANE > 8 && tag != GAME_TAG.CURRENT_HEALING_POWER)
```

OnTagChanged 处理器通过算术范围检查捕获 CURRENT_TEMP_SPELLPOWER_* 系列的 tag 变更。`tag - CURRENT_TEMP_SPELLPOWER_ARCANE > 8` 表示在 2250 到 2250+8 范围内的 tag 变更都会触发处理。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_SPELLPOWER_ARCANE | 1936 | 常驻奥术法强 -- 与 CURRENT_TEMP_SPELLPOWER_ARCANE 并列读取于同一 switch case |
| CURRENT_TEMP_SPELLPOWER_BASE | 2258 | 临时法强的基础汇总值 -- 在 IsSpellpowerTemporary() 中累加各派系的临时法强 |
| CURRENT_TEMP_SPELLPOWER_FEL | 2251 | 同系列 -- 邪能临时法强 |
| CURRENT_TEMP_SPELLPOWER_FIRE | 2252 | 同系列 -- 火焰临时法强 |

## 值语义

**类型**：数值（int）-- 临时法术强度

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无临时奥术法强加成 |
| 正整数 | 奥术法术的临时法强值 -- 在法术伤害计算中乘以因子后加到总法强 |

写入由服务端控制。推测在增益效果（如 Spell Damage +N 光环）生效时设置，效果结束时清除。
