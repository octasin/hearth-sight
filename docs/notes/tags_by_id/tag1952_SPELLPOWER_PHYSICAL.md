# SPELLPOWER_PHYSICAL (1952)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 1 records (KEYWORD_TEXT.json 1) | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

SPELLPOWER_PHYSICAL 是一个**标记 tag**——它标记一个实体（通常是随从）具有"物理法术伤害"属性。与 `CURRENT_SPELLPOWER_PHYSICAL`（tag 1943，运行时累加值）不同，SPELLPOWER_PHYSICAL 是卡牌本身的静态属性，表示"此随从提供物理法强"。

游戏在多个层面使用此标记：
- `GetSpellPowerSchool()` 通过检查实体身上有哪些 SPELLPOWER_X tag 来判断该实体属于哪个法术学派
- `HasSpellPower()` 将此 tag 纳入"是否具有法强"的综合判断
- 卡牌重放（rewind）系统将其列入需要保留的 tag 列表
- TooltipPanelManager 将其纳入法强关键词提示的 tag 数组

值得注意的是：此 tag 有 KEYWORD_TEXT 定义（游戏内关键词文本），但 CARD_TAG.json 中无记录——当前版本没有卡牌静态配置此 tag。KEYWORD_TEXT 的存在说明此 tag 是为物理学派法强机制预留的，对应 `TAG_SPELL_SCHOOL.PHYSICAL_COMBAT` 学派。此 tag 在 GetSpellPowerSchool() 和 HasSpellPower() 中都是检查链的最后一项。

### 值的来源

KEYWORD_TEXT 中有一条关键词文本记录。无 CARD_TAG 记录——当前版本无卡牌配置此 tag 值。如果被使用，值来自 dbf 静态配置。

### 生命周期

此 tag 是卡牌的静态属性，对局中通常不变。

## 代码引用

### EntityBase.cs — `GetSpellPowerSchool()`（行：736）

```csharp
public TAG_SPELL_SCHOOL GetSpellPowerSchool()
{
    if (this.HasTag(GAME_TAG.SPELLPOWER))
    {
        return TAG_SPELL_SCHOOL.NONE;
    }
    if (this.HasTag(GAME_TAG.SPELLPOWER_ARCANE))
    {
        return TAG_SPELL_SCHOOL.ARCANE;
    }
    // ... FIRE, FROST, NATURE, HOLY, SHADOW, FEL 检查 ...
    if (this.HasTag(GAME_TAG.SPELLPOWER_PHYSICAL))
    {
        return TAG_SPELL_SCHOOL.PHYSICAL_COMBAT;
    }
    return TAG_SPELL_SCHOOL.NONE;
}
```

SPELLPOWER_PHYSICAL 是 GetSpellPowerSchool() 中检查的最后一个学派。

### EntityBase.cs — `HasSpellPower()`（行：746）

```csharp
public bool HasSpellPower()
{
    return this.HasTag(GAME_TAG.SPELLPOWER)
        || this.HasTag(GAME_TAG.SPELLPOWER_ARCANE)
        || this.HasTag(GAME_TAG.SPELLPOWER_FIRE)
        || this.HasTag(GAME_TAG.SPELLPOWER_FROST)
        || this.HasTag(GAME_TAG.SPELLPOWER_NATURE)
        || this.HasTag(GAME_TAG.SPELLPOWER_HOLY)
        || this.HasTag(GAME_TAG.SPELLPOWER_SHADOW)
        || this.HasTag(GAME_TAG.SPELLPOWER_FEL)
        || this.HasTag(GAME_TAG.SPELLPOWER_PHYSICAL);
}
```

SPELLPOWER_PHYSICAL 是 HasSpellPower() 判断链中的最后一项。

### RewindGameSpellController.cs — tag 保留列表（行：219）

```csharp
GAME_TAG.SPELLPOWER_PHYSICAL,
```

列入 game state 回滚时的 tag 保留列表。

### TooltipPanelManager.cs — spellpowerTags 数组（行：2420）

```csharp
private static readonly GAME_TAG[] spellpowerTags = new GAME_TAG[]
{
    GAME_TAG.SPELLPOWER,
    // ... ARCANE, FIRE, FROST, NATURE, HOLY, SHADOW, FEL ...
    GAME_TAG.SPELLPOWER_PHYSICAL
};
```

spellpowerTags 数组的最后一个元素，用于法强关键词提示的 UI 渲染。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLPOWER | 192 | 通用法强标记，优先级高于学派法强 |
| SPELLPOWER_ARCANE | 1945 | 同系列——奥术学派标记 |
| SPELLPOWER_FIRE | 1946 | 同系列——火焰学派标记 |
| SPELLPOWER_FROST | 1947 | 同系列——冰霜学派标记 |
| SPELLPOWER_NATURE | 1948 | 同系列——自然学派标记 |
| SPELLPOWER_HOLY | 1949 | 同系列——神圣学派标记 |
| SPELLPOWER_SHADOW | 1950 | 同系列——暗影学派标记 |
| SPELLPOWER_FEL | 1951 | 同系列——邪能学派标记 |
| CURRENT_SPELLPOWER_PHYSICAL | 1943 | 运行时累加值 |

## 值语义

**类型**：布尔标记

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 实体不提供物理法强 |
| 1 | 实体提供物理法术伤害加成 |

**dbf**：CARD_TAG.json 中 0 条记录——当前版本无卡牌静态配置物理法强标记。KEYWORD_TEXT.json 中 1 条关键词文本记录（m_ID=108, `GLOBAL_KEYWORD_SPELLPOWER_PHYSICAL`），tooltipInitOrder=23000，说明游戏已定义物理学派法强的 UI 文本，机制已预留。
