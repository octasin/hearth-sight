# CURRENT_TEMP_SPELLPOWER_FIRE (2252)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

CURRENT_TEMP_SPELLPOWER_FIRE 存储火焰（Fire）法术派系的临时法术强度加成。与 CURRENT_TEMP_SPELLPOWER_* 系列的其他 tag 功能相同。

客户端在 Player 类中两处消费：
1. **`IsSpellpowerTemporary()`**：累加到临时法强基础值判断
2. **法术伤害计算**：乘以因子后加到派系总法强

OnTagChanged 处理器中有 CURRENT_TEMP_SPELLPOWER 范围内的 tag 变更监听（与 2250 共享同一处理器）。

## 代码引用

### Player.cs -- `IsSpellpowerTemporary()` (行: 187)

```csharp
		case TAG_SPELL_SCHOOL.FIRE:
			num += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_FIRE);
			num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_FIRE);
			break;
```

### Player.cs -- 法术伤害计算 (行: 234)

```csharp
		case TAG_SPELL_SCHOOL.FIRE:
			num2 += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_FIRE);
			num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_FIRE) * num;
			break;
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_SPELLPOWER_FIRE | 1937 | 常驻火焰法强 -- 与 CURRENT_TEMP_SPELLPOWER_FIRE 并列读取于同一 switch case |
| CURRENT_TEMP_SPELLPOWER_ARCANE | 2250 | 同系列 -- 奥术临时法强 |
| CURRENT_TEMP_SPELLPOWER_FEL | 2251 | 同系列 -- 邪能临时法强 |

## 值语义

**类型**：数值（int）

| 值 | 含义 |
|----|------|
| 0 | 无临时火焰法强 |
| 正整数 | 火焰法术的临时法强加成 |

推测由服务端在增益效果生效时设置。
