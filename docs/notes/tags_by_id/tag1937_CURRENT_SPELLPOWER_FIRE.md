# CURRENT_SPELLPOWER_FIRE (1937)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 1 records (CARD_TAG.json) | `_query_card_tag.py` → 1 cards

## 机制

存储玩家当前对火焰（Fire）法术的法术伤害加成值。与 CURRENT_SPELLPOWER_ARCANE（1936）属于同一系统——按法术派系细分的法强系列 tag。在 `Player.IsSpellpowerTemporary()` 的 switch 分支中，当 `spellSchool == TAG_SPELL_SCHOOL.FIRE` 时读取此 tag 并累加到总法强值中。

与 CURRENT_SPELLPOWER_ARCANE 相同，OnTagChanged 中通过统一的数值范围检查识别法强系列 tag 的变化并触发 UI 刷新。

dbf 中有 1 条 CARD_TAG 记录——说明至少有一张卡牌静态配置了火焰法强值。

### 值的来源

dbf 中有 1 条 CARD_TAG 记录。运行时大部分值由服务端根据场上法术伤害光环实时计算和更新。

### 生命周期

对局中随光环和随从状态实时变化。客户端在法术伤害计算和 UI 刷新时读取。

## 代码引用

### Player.cs — `IsSpellpowerTemporary()` 火焰法强读取（行：185-188）

```csharp
case TAG_SPELL_SCHOOL.FIRE:
    num += base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_FIRE);
    num2 += base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_FIRE);
    break;
```

当 `spellSchool` 参数为 FIRE 时，读取 `CURRENT_SPELLPOWER_FIRE` 和 `CURRENT_TEMP_SPELLPOWER_FIRE` 分别累加到 `num`（永久法强）和 `num2`（临时法强）。

### Player.cs — OnTagChanged 法强系列识别（行：1732-1736）

```csharp
if (tag != GAME_TAG.ARMOR_GAINED_THIS_GAME && tag - GAME_TAG.CURRENT_SPELLPOWER_ARCANE > 7)
{
    return;
}
IL_3CA:
this.UpdateHandCardPowersText(false);
```

通过 `tag - GAME_TAG.CURRENT_SPELLPOWER_ARCANE` 计算偏移量——CURRENT_SPELLPOWER_FIRE（1937）的偏移为 1（1937 - 1936 = 1），仍在 ≤ 7 的范围内，因此被正确识别为法强系列并触发 UI 更新。

### GAME_TAG.cs — 枚举定义（行：~2481 附近）

```csharp
CURRENT_SPELLPOWER_FIRE = 1937,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_SPELLPOWER_ARCANE | 1936 | 同系列：奥术法术法强。OnTagChanged 以此 tag 为基址进行范围检查 |
| CURRENT_SPELLPOWER_BASE | 1189 | 基础法强——与派系特定法强累加 |
| CURRENT_TEMP_SPELLPOWER_FIRE | — | 临时火焰法强——与 CURRENT_SPELLPOWER_FIRE 并列累加 |
| CURRENT_SPELLPOWER_FROST | — | 同系列：冰霜法术法强 |
| CURRENT_SPELLPOWER_NATURE | — | 同系列：自然法术法强 |
| CURRENT_SPELLPOWER_HOLY | — | 同系列：神圣法术法强 |
| CURRENT_SPELLPOWER_SHADOW | — | 同系列：暗影法术法强 |
| CURRENT_SPELLPOWER_FEL | — | 同系列：邪能法术法强 |
| CURRENT_SPELLPOWER_PHYSICAL | — | 同系列：物理法术法强 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无火焰法强加成 |
| N（N > 0） | 火焰法术伤害 +N。与 CURRENT_SPELLPOWER_BASE 累加后得到总火焰法强 |
