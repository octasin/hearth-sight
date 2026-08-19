# CURRENT_TEMP_SPELLPOWER_BASE (2258)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

CURRENT_TEMP_SPELLPOWER_BASE 存储临时法术强度的基础汇总值。与 CURRENT_TEMP_SPELLPOWER_<派系> 系列（2250-2257）不同，此 tag 不区分法术派系 -- 它是一个全局的临时法强基数，类似 CURRENT_SPELLPOWER_BASE 是常驻法强基数，而 CURRENT_TEMP_SPELLPOWER_BASE 是其临时版本。

客户端在 Player 类中两处消费：
1. **`IsSpellpowerTemporary()`**：作为 `num2` 的初始值 -- 在此基础上再加当前派系的临时法强。判断逻辑为 `num==0 && num2>0`，即"无常驻但有临时法强"
2. **`TotalSpellpower()`**：乘以因子 `num` 后直接加入总法强计算（独立于派系 switch case，对所有法术生效）

与各派系临时法强不同的是，CURRENT_TEMP_SPELLPOWER_BASE 在 switch 外部读取，其贡献不受 TAG_SPELL_SCHOOL 分支影响 -- 无论什么派系法术都享受此加成。

## 代码引用

### Player.cs -- `IsSpellpowerTemporary()` (行: 178)

```csharp
	public bool IsSpellpowerTemporary(TAG_SPELL_SCHOOL spellSchool = TAG_SPELL_SCHOOL.NONE)
	{
		int num = base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE);
		int num2 = base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_BASE);
		switch (spellSchool)
		{
			// 各派系累加 num += CURRENT_SPELLPOWER_<X>, num2 += CURRENT_TEMP_SPELLPOWER_<X>
		}
		return num == 0 && num2 > 0;
```

方法开始时先读取 CURRENT_SPELLPOWER_BASE 和 CURRENT_TEMP_SPELLPOWER_BASE 作为基数，然后在 switch 中按派系累加。num2 的初始值来自 CURRENT_TEMP_SPELLPOWER_BASE。

### Player.cs -- `TotalSpellpower()` (行: 261)

```csharp
		// switch 按派系累加 num2
		}
		int num3 = base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_BASE) * num;
		int tag = ent.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE);
		return base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE) - base.GetTag(GAME_TAG.CURRENT_NEGATIVE_SPELLPOWER) + num2 + num3 + tag;
	}
```

在总法强计算的最后，CURRENT_TEMP_SPELLPOWER_BASE 乘以因子 `num` 后以 `num3` 变量加入总和。它与 `num2`（派系法强）和 `tag`（对象常驻法强）并列累加。`num` 可被法强倍增效果（如 SPELLPOWER_DOUBLE=356）放大。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_SPELLPOWER_BASE | 291 | 常驻法强基础值 -- IsSpellpowerTemporary() 中 num 的初始值来自此 tag |
| CURRENT_NEGATIVE_SPELLPOWER | 651 | 负法强惩罚 -- TotalSpellpower() 中从总和中扣除 |
| CURRENT_TEMP_SPELLPOWER_ARCANE | 2250 | 各派系临时法强 -- 在 switch case 中累加到 num2 |

## 值语义

**类型**：数值（int）-- 临时法术强度基础值

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无全派系临时法强加成 |
| 正整数 | 临时法强基数 -- 对所有法术派系生效，在 TotalSpellpower() 中乘以因子后加入总和 |

写入由服务端控制。推测在全局临时法强增益（如"本回合所有法术获得 +N 法强"）生效时设置。
