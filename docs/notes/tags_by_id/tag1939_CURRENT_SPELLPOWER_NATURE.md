# CURRENT_SPELLPOWER_NATURE (1939)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

CURRENT_SPELLPOWER_NATURE 记录当前玩家拥有的**自然法术伤害加成**——即只对自然（NATURE）法术学派生效的法强。

这是分学派法强系统的一部分。每个法术学派（奥术/火焰/冰霜/自然/神圣/暗影/邪能/物理）都有独立的 `CURRENT_SPELLPOWER_<学派>` tag，与通用的 `SPELLPOWER`（tag 192）和 `CURRENT_SPELLPOWER_BASE`（tag 291）并行存在。实际对局中，某个卡牌可能提供"自然法术伤害+2"的效果，此时该 tag 的值会被设为 2。

### 值的来源

值由服务端写入——客户端代码只有读取（GetTag）。写入方未在客户端代码中暴露。

### 生命周期

每当局中的 aura（光环）或 enchantment 变化时，服务端可能更新该值。在 `TotalSpellpower()` 方法中，每次计算总法强时都会读取该 tag 的当前值，因此对局中可能随光环变化而增减。`IsSpellpowerTemporary()` 通过对比此 tag 和 `CURRENT_TEMP_SPELLPOWER_NATURE` 来判断当前自然法强是否全为临时加成。

## 代码引用

### Player.cs — `IsSpellpowerTemporary()`（行：194）

```csharp
public bool IsSpellpowerTemporary(TAG_SPELL_SCHOOL spellSchool = TAG_SPELL_SCHOOL.NONE)
{
    int num = base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE);
    int num2 = base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_BASE);
    switch (spellSchool)
    {
    // ...
    case TAG_SPELL_SCHOOL.NATURE:
        num += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_NATURE);
        num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_NATURE);
        break;
    // ...
    }
    return num == 0 && num2 > 0;
}
```

此方法判断指定学派的法强是否全部来自临时来源。首先累加该学派的基础法强（`CURRENT_SPELLPOWER_NATURE` + `CURRENT_SPELLPOWER_BASE`）和临时法强（`CURRENT_TEMP_SPELLPOWER_NATURE` + `CURRENT_TEMP_SPELLPOWER_BASE`），然后检查：基础总和为 0 且临时总和 > 0 → 纯临时法强。

### Player.cs — `TotalSpellpower()`（行：241）

```csharp
public int TotalSpellpower(Entity ent, TAG_SPELL_SCHOOL spellSchool = TAG_SPELL_SCHOOL.NONE)
{
    int num = 1;
    if (ent.HasTag(GAME_TAG.SECRET) || ent.HasTag(GAME_TAG.SIGIL))
    {
        num = 0;
    }
    int num2 = 0;
    switch (spellSchool)
    {
    // ...
    case TAG_SPELL_SCHOOL.NATURE:
        num2 += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_NATURE);
        num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_NATURE) * num;
        break;
    // ...
    }
    int num3 = base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_BASE) * num;
    int tag = ent.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE);
    return base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE)
        - base.GetTag(GAME_TAG.CURRENT_NEGATIVE_SPELLPOWER)
        + num2 + num3 + tag;
}
```

此方法计算指定实体的总法强值。对自然学派，取出玩家身上的 `CURRENT_SPELLPOWER_NATURE`（永久法强）和 `CURRENT_TEMP_SPELLPOWER_NATURE`（临时法强），临时法强受 SECRET/SIGIL 标记限制（秘密/符咒不受临时法强加成）。最终结果综合基础法强、负面法强、各学派法强和实体自身 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLPOWER | 192 | 通用法强，不区分学派 |
| CURRENT_SPELLPOWER_BASE | 291 | 通用基础法强，与学派法强累加 |
| CURRENT_SPELLPOWER_ARCANE | 1936 | 同系列——奥术学派法强 |
| CURRENT_SPELLPOWER_FIRE | 1937 | 同系列——火焰学派法强 |
| CURRENT_SPELLPOWER_FROST | 1938 | 同系列——冰霜学派法强 |
| CURRENT_SPELLPOWER_HOLY | 1940 | 同系列——神圣学派法强 |
| CURRENT_SPELLPOWER_SHADOW | 1941 | 同系列——暗影学派法强 |
| CURRENT_SPELLPOWER_FEL | 1942 | 同系列——邪能学派法强 |
| CURRENT_SPELLPOWER_PHYSICAL | 1943 | 同系列——物理学派法强 |
| CURRENT_TEMP_SPELLPOWER_NATURE | 2254 | 对应临时自然法强，同一 switch case 中读取 |
| CURRENT_TEMP_SPELLPOWER_BASE | 2258 | 通用临时法强基础值 |
| CURRENT_NEGATIVE_SPELLPOWER | 651 | 负面法强（减值），在 TotalSpellpower 中被扣除 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无自然法强加成 |
| N > 0 | 自然法术伤害 +N |

**dbf**：CARD_TAG.json 中 1 条记录（cardId 75082），tagValue=1，均为 isReferenceTag。该卡牌提供了此 tag 作为引用标记，实际数值由运行时 aura 决定。
