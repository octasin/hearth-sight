# CURRENT_TEMP_SPELLPOWER_FEL (2251)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

CURRENT_TEMP_SPELLPOWER_FEL 存储邪能（Fel）法术派系的临时法术强度加成。与 CURRENT_TEMP_SPELLPOWER_* 系列的其他 tag 功能相同 -- 区别仅在于对应的法术派系。

客户端在 Player 类中两处消费：
1. **`IsSpellpowerTemporary()`**：累加到临时法强基础值判断
2. **法术伤害计算**：乘以因子后加到派系总法强

## 代码引用

### Player.cs -- `IsSpellpowerTemporary()` (行: 207)

```csharp
		case TAG_SPELL_SCHOOL.FEL:
			num += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_FEL);
			num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_FEL);
			break;
```

### Player.cs -- 法术伤害计算 (行: 254)

```csharp
		case TAG_SPELL_SCHOOL.FEL:
			num2 += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_FEL);
			num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_FEL) * num;
			break;
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_SPELLPOWER_FEL | 1942 | 常驻邪能法强 -- 与 CURRENT_TEMP_SPELLPOWER_FEL 并列读取于同一 switch case |
| CURRENT_TEMP_SPELLPOWER_ARCANE | 2250 | 同系列 -- 奥术临时法强 |
| CURRENT_TEMP_SPELLPOWER_FIRE | 2252 | 同系列 -- 火焰临时法强 |

## 值语义

**类型**：数值（int）

| 值 | 含义 |
|----|------|
| 0 | 无临时邪能法强 |
| 正整数 | 邪能法术的临时法强加成 |

推测由服务端在增益效果生效时设置。
