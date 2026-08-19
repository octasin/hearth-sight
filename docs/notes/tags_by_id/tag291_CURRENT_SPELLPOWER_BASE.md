# CURRENT_SPELLPOWER_BASE (291)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 3 files, 6 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

CURRENT_SPELLPOWER_BASE 是挂在 Player 上的数值 tag，表示当前玩家的基础法术伤害加成（法强）。与 CURRENT_TEMP_SPELLPOWER_BASE（临时法强）配合使用——Player 通过比较两者判断法强是否为临时效果：若两者不等，说明有临时法强（如"在本回合中"获得的法强）。

客户端在三处读取：
1. **Player.IsSpellpowerTemporary()**：将 CURRENT_SPELLPOWER_BASE 与 CURRENT_TEMP_SPELLPOWER_BASE 对比——若不等则法强有临时部分。
2. **Player 法强计算**（行 262-263）：汇总基础法强 + 各派系法强 + 临时法强 + 实体法强，减去负法强，得到最终法强值。
3. **CardTextBuilder.OnTagChange()**：监听法强变化，刷新卡牌文本（法强影响伤害数值显示）。

写入方未在客户端代码中——值由服务端根据场上法强来源（随从、英雄技能等）动态计算。

### 值的来源

服务端计算。汇总所有"法术伤害 +N"光环和效果。

### 生命周期

实时变化——场上随从进出、法强 buff 增减时更新。客户端通过 tag 变更监听刷新 UI。

## 代码引用

### Player.cs — `IsSpellpowerTemporary()`（行：175-179）

```csharp
public bool IsSpellpowerTemporary(TAG_SPELL_SCHOOL spellSchool = TAG_SPELL_SCHOOL.NONE)
{
    int num = base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE);
    int num2 = base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_BASE);
    switch (spellSchool)
    {
```

读取 CURRENT_SPELLPOWER_BASE 作为法强判断的基准值。与 CURRENT_TEMP_SPELLPOWER_BASE 对比，后续按法术派系叠加各派系法强（ARCANE、FIRE、FROST 等）。

### Player.cs — 法强总值计算（行：261-263）

```csharp
int num3 = base.GetTag(GAME_TAG.CURRENT_TEMP_SPELLPOWER_BASE) * num;
int tag = ent.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE);
return base.GetTag(GAME_TAG.CURRENT_SPELLPOWER_BASE) - base.GetTag(GAME_TAG.CURRENT_NEGATIVE_SPELLPOWER) + num2 + num3 + tag;
```

最终法强值 = 基础法强 - 负法强 + 各派系临时法强 + 实体特定法强。CURRENT_SPELLPOWER_BASE 参与了基础值、临时倍率计算、和最终汇总三项。

### Player.cs — tag 变更监听（行：1552）

```csharp
else if (tag != GAME_TAG.CURRENT_SPELLPOWER_BASE)
{
    if (tag != GAME_TAG.TEMP_RESOURCES)
    {
        if (tag != GAME_TAG.OVERLOAD_OWED)
        {
            return;
```

在 Player.OnTagChanged 中，CURRENT_SPELLPOWER_BASE 被列入需要处理的关键 tag——变化时不提前 return，继续执行后续 UI 刷新逻辑。

### CardTextBuilder.cs — `OnTagChange()`（行：174）

```csharp
if (tag != GAME_TAG.CURRENT_SPELLPOWER_BASE)
{
    if (tag == GAME_TAG.OVERRIDECARDTEXTBUILDER && card != null && card.GetActor() != null)
    {
```

CardTextBuilder 监听 CURRENT_SPELLPOWER_BASE 变化——当法强值改变时，刷新卡牌上显示的伤害数值文本。

### RewindGameSpellController.cs — 快照 tag 列表（行：211）

```csharp
GAME_TAG.CURRENT_SPELLPOWER_BASE,
GAME_TAG.SPELLPOWER_ARCANE,
GAME_TAG.SPELLPOWER_FIRE,
GAME_TAG.SPELLPOWER_FROST,
GAME_TAG.SPELLPOWER_NATURE,
GAME_TAG.SPELLPOWER_HOLY,
GAME_TAG.SPELLPOWER_SHADOW,
GAME_TAG.SPELLPOWER_FEL,
GAME_TAG.SPELLPOWER_PHYSICAL,
```

CURRENT_SPELLPOWER_BASE 被纳入 RewindGameSpellController 的快照 tag 列表——当触发"回滚"效果时，此 tag 的值与其他法强派系 tag 一起被捕获和恢复。这确认了法强值是游戏状态快照的一部分。

## dbf 数据

无 dbf 记录——CURRENT_SPELLPOWER_BASE 是纯运行时 Player tag，由服务端实时计算。

## 值语义

**类型**：整数。表示玩家当前的基础法强加成。正常范围通常 0 ~ N（N 为法术伤害光环叠加总量）。负值可能表示负法强效果。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_TEMP_SPELLPOWER_BASE | 292 | 同计算链——临时法强，与 CURRENT_SPELLPOWER_BASE 对比判断临时性 |
| CURRENT_NEGATIVE_SPELLPOWER | 不详 | 同计算链——负法强，从总值中减去 |
| CURRENT_SPELLPOWER_ARCANE | 不详 | 同计算链——奥术派系法强 |
| OVERRIDECARDTEXTBUILDER | 不详 | 同 OnTagChange 监听——卡牌文本刷新 |
