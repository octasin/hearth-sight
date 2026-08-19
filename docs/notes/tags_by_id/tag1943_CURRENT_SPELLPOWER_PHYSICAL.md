# CURRENT_SPELLPOWER_PHYSICAL (1943)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

CURRENT_SPELLPOWER_PHYSICAL 记录当前玩家拥有的**物理法术伤害加成**——即只对物理（PHYSICAL_COMBAT）法术学派生效的法强。

这是分学派法强系统的一部分。每个法术学派（奥术/火焰/冰霜/自然/神圣/暗影/邪能/物理）都有独立的 `CURRENT_SPELLPOWER_<学派>` tag，与通用的 `SPELLPOWER`（tag 192）和 `CURRENT_SPELLPOWER_BASE`（tag 291）并行存在。

除了参与 `IsSpellpowerTemporary()` 和 `TotalSpellpower()` 的计算外，此 tag 还作为 tag 变更处理中的一个边界判断条件（见第三处代码引用）。

### 值的来源

值由服务端写入——客户端代码只有读取（GetTag）。写入方未在客户端代码中暴露。

### 生命周期

每当局中的光环或 enchantment 变化时，服务端可能更新该值。在 `TotalSpellpower()` 方法中，每次计算总法强时都会读取该 tag 的当前值，因此对局中可能随光环变化而增减。

## 代码引用

### Player.cs — `IsSpellpowerTemporary()`（行：210）

```csharp
public bool IsSpellpowerTemporary(TAG_SPELL_SCHOOL spellSchool = TAG_SPELL_SCHOOL.NONE)
{
    int num = base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE);
    int num2 = base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_BASE);
    switch (spellSchool)
    {
    // ...
    case TAG_SPELL_SCHOOL.PHYSICAL_COMBAT:
        num += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_PHYSICAL);
        num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_PHYSICAL);
        break;
    }
    return num == 0 && num2 > 0;
}
```

判断物理学派的法强是否全部来自临时来源。累加基础法强和临时法强后检查：基础总和为 0 且临时总和 > 0 → 纯临时法强。

### Player.cs — `TotalSpellpower()`（行：257）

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
    case TAG_SPELL_SCHOOL.PHYSICAL_COMBAT:
        num2 += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_PHYSICAL);
        num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_PHYSICAL) * num;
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

计算指定实体的总法强值。对物理学派，取出 `CURRENT_SPELLPOWER_PHYSICAL`（永久法强）和 `CURRENT_TEMP_SPELLPOWER_PHYSICAL`（临时法强），临时法强受 SECRET/SIGIL 限制。

### Player.cs — tag 变更处理（行：1669）

```csharp
if (tag > GAME_TAG.CURRENT_SPELLPOWER_PHYSICAL)
{
    if (tag <= GAME_TAG.CURRENT_HEALING_POWER)
    {
        if (tag != GAME_TAG.CORPSES)
        {
            if (tag - GAME_TAG.CURRENT_TEMP_SPELLPOWER_ARCANE > 8
                && tag != GAME_TAG.CURRENT_HEALING_POWER)
            {
                return;
            }
            goto IL_3CA;
        }
    }
```

在 tag 变更事件处理中，`CURRENT_SPELLPOWER_PHYSICAL` 被用作阈值判断——ID 大于此 tag 的变更事件需要进一步区分处理。这意味着此 tag 是 CURRENT_SPELLPOWER 系列的最后一个（ID 1943，在分学派法强 tag 中 ID 最大），之后的 tag（如 CURRENT_HEALING_POWER）属于不同系统。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLPOWER | 192 | 通用法强，不区分学派 |
| CURRENT_SPELLPOWER_BASE | 291 | 通用基础法强，与学派法强累加 |
| CURRENT_SPELLPOWER_ARCANE | 1936 | 同系列——奥术学派法强 |
| CURRENT_SPELLPOWER_FIRE | 1937 | 同系列——火焰学派法强 |
| CURRENT_SPELLPOWER_FROST | 1938 | 同系列——冰霜学派法强 |
| CURRENT_SPELLPOWER_NATURE | 1939 | 同系列——自然学派法强 |
| CURRENT_SPELLPOWER_HOLY | 1940 | 同系列——神圣学派法强 |
| CURRENT_SPELLPOWER_SHADOW | 1941 | 同系列——暗影学派法强 |
| CURRENT_SPELLPOWER_FEL | 1942 | 同系列——邪能学派法强 |
| CURRENT_TEMP_SPELLPOWER_PHYSICAL | 2256 | 对应临时物理学法强，同一 switch case 中读取 |
| CURRENT_TEMP_SPELLPOWER_BASE | 2258 | 通用临时法强基础值 |
| CURRENT_NEGATIVE_SPELLPOWER | 651 | 负面法强（减值），在 TotalSpellpower 中被扣除 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无物理学法强加成 |
| N > 0 | 物理法术伤害 +N |

**dbf**：无 dbf 记录——当前版本无卡牌直接引用此 tag，纯运行时计算。
