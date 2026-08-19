# CURRENT_TEMP_SPELLPOWER_SHADOW (2257)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

CURRENT_TEMP_SPELLPOWER_SHADOW 存储暗影（Shadow）法术派系的临时法术强度加成。它是 CURRENT_TEMP_SPELLPOWER_* 系列 tag 中的最后一个（ID 2250-2257，共 8 个派系）。与 CURRENT_SPELLPOWER_* 系列的常驻法强不同，临时法强是增益效果带来的额外加成。

客户端在 Player 类中两处消费：
1. **`IsSpellpowerTemporary()`**：累加临时法强到临时基础法强，用于判断某派系的法强是否包含临时成分
2. **`TotalSpellpower()`**：读取临时法强值并乘以特定因子加到该派系的总法强中

同系列 tag 共享相同的消费模式 -- 仅对应的法术派系不同。

## 代码引用

### Player.cs -- `IsSpellpowerTemporary()` (行: 203)

```csharp
		case TAG_SPELL_SCHOOL.SHADOW:
			num += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_SHADOW);
			num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_SHADOW);
			break;
```

### Player.cs -- `TotalSpellpower()` (行: 250)

```csharp
		case TAG_SPELL_SCHOOL.SHADOW:
			num2 += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_SHADOW);
			num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_SHADOW) * num;
			break;
```

临时法强乘以因子 `num` 后加到派系总法强。`num` 初始为 1，可被法强倍增效果放大。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_SPELLPOWER_SHADOW | 1941 | 常驻暗影法强 -- 与 CURRENT_TEMP_SPELLPOWER_SHADOW 并列读取于同一 switch case |
| CURRENT_TEMP_SPELLPOWER_BASE | 2258 | 临时法强的基础汇总值 |
| CURRENT_TEMP_SPELLPOWER_ARCANE | 2250 | 同系列 -- 奥术临时法强（系列第一个） |

## 值语义

**类型**：数值（int）-- 临时法术强度

| 值 | 含义 |
|----|------|
| 0 或不存在 | 无临时暗影法强加成 |
| 正整数 | 暗影法术的临时法强值 -- 在 TotalSpellpower() 中乘以因子后加入总法强 |

写入由服务端控制。推测在增益效果生效时设置，效果结束时清除。
