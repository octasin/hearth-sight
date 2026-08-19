# CURRENT_SPELLPOWER_ARCANE (1936)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 1 file, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

存储玩家当前对奥术（Arcane）法术的法术伤害加成值。这是一个玩家级别的运行时 tag，属于按法术派系细分的法强系统的一部分——每个法术派系（奥术、火焰、冰霜、自然、神圣、暗影、邪能、物理）都有独立的 `CURRENT_SPELLPOWER_*` tag，存储该派系的当前法强值。

客户端有三处消费，均在 Player.cs 中：

1. **实时法强计算**：在 `GetSpellpower()` 和 `IsSpellpowerTemporary()` 中，根据当前法术的派系（`spellSchool` 参数）通过 switch 分支选择对应的 CAPITAL_SPELLPOWER_* tag 读取加成值。
2. **OnTagChanged UI 刷新**：当此 tag（或法强系列中的任意 tag）值变化时，触发手牌卡牌战力文字和英雄技能大卡的 UI 更新。

### 值的来源

dbf 无记录——运行时玩家状态 tag。由服务端根据玩家场上的法术伤害光环实时计算。

### 生命周期

对局中实时变化——随随从入场/离场、aura 生效/失效而动态更新。客户端在计算法术伤害和 UI 刷新时读取。

## 代码引用

### Player.cs — `IsSpellpowerTemporary()` 按派系读取（行：175-184）

```csharp
public bool IsSpellpowerTemporary(TAG_SPELL_SCHOOL spellSchool = TAG_SPELL_SCHOOL.NONE)
{
    int num = base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE);
    int num2 = base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_BASE);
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

按法术派系选择对应法强 tag：基础法强（`CURRENT_SPELLPOWER_BASE`）+ 派系特定法强（如 `CURRENT_SPELLPOWER_ARCANE`）分别累加。同时也有对应的临时法强版本（`CURRENT_TEMP_SPELLPOWER_*`）。

### Player.cs — OnTagChanged UI 刷新（行：1732-1736）

```csharp
if (tag != GAME_TAG.ARMOR_GAINED_THIS_GAME && tag - GAME_TAG.CURRENT_SPELLPOWER_ARCANE > 7)
{
    return;
}
IL_3CA:
this.UpdateHandCardPowersText(false);
```

OnTagChanged 处理中，通过计算 `tag - GAME_TAG.CURRENT_SPELLPOWER_ARCANE` 是否 ≤ 7 来判断当前变更的 tag 是否属于法强系列（CURRENT_SPELLPOWER_ARCANE 到 CURRENT_SPELLPOWER_ARCANE+7 涵盖了所有派系法强 tag）。若是法强系列 tag 变化，触发手牌战力文字 UI 刷新。

### GAME_TAG.cs — 枚举定义（行：~2480 附近）

```csharp
CURRENT_SPELLPOWER_ARCANE = 1936,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_SPELLPOWER_BASE | 1189 | 基础法强值——与派系特定法强累加得到总法强 |
| CURRENT_TEMP_SPELLPOWER_ARCANE | — | 临时奥术法强——与 CURRENT_SPELLPOWER_ARCANE 并列累加于 `num2` |
| CURRENT_SPELLPOWER_FIRE | 1937 | 同系列：火焰法术法强 |
| CURRENT_SPELLPOWER_FROST | — | 同系列：冰霜法术法强 |
| CURRENT_SPELLPOWER_NATURE | — | 同系列：自然法术法强 |
| CURRENT_SPELLPOWER_HOLY | — | 同系列：神圣法术法强 |
| CURRENT_SPELLPOWER_SHADOW | — | 同系列：暗影法术法强 |
| CURRENT_SPELLPOWER_FEL | — | 同系列：邪能法术法强 |
| CURRENT_SPELLPOWER_PHYSICAL | — | 同系列：物理法术法强 |

八个派系特定法强 tag 在 OnTagChanged 中通过统一的数值范围检查（`tag - GAME_TAG.CURRENT_SPELLPOWER_ARCANE > 7`）被集体识别为法强系列。

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 无奥术法强加成 |
| N（N > 0） | 奥术法术伤害 +N。与 CURRENT_SPELLPOWER_BASE 累加后得到总奥术法强 |
