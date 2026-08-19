# SPELLPOWER_ARCANE (1945)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 65 records (CARD_TAG.json 64 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` → 64 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

SPELLPOWER_ARCANE 是一个**标记 tag**——它标记一个实体（通常是随从）具有"奥术法术伤害"属性。与 `CURRENT_SPELLPOWER_ARCANE`（tag 1936，运行时累加值）不同，SPELLPOWER_ARCANE 是卡牌本身的静态属性，表示"此随从提供奥术法强"。

当一张卡牌的 dbf 数据中配置了 `SPELLPOWER_ARCANE = 1`，游戏会在多个层面使用此标记：
- `GetSpellPowerSchool()` 通过检查实体身上有哪些 SPELLPOWER_X tag 来判断该实体属于哪个法术学派
- `HasSpellPower()` 将此 tag 纳入"是否具有法强"的综合判断
- 卡牌重放（rewind）系统将其列入需要保留的 tag 列表
- TooltipPanelManager 将其纳入法强关键词提示的 tag 数组

### 值的来源

值由 dbf 静态配置——卡牌在 CARD_TAG 中设定 `SPELLPOWER_ARCANE = 1`（所有 64 条记录的 tagValue 均为 1）。KEYWORD_TEXT 中有一条记录定义了此 tag 的游戏内文本。

### 生命周期

此 tag 是卡牌的静态属性，对局中通常不变。当随从进场时此 tag 已存在，当随从离场时随之移除。与运行时的 CURRENT_SPELLPOWER_ARCANE 不同，此 tag 不会因光环效果而增减。

## 代码引用

### EntityBase.cs — `GetSpellPowerSchool()`（行：708）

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
    if (this.HasTag(GAME_TAG.SPELLPOWER_FIRE))
    {
        return TAG_SPELL_SCHOOL.FIRE;
    }
    // ... FROST, NATURE, HOLY, SHADOW, FEL, PHYSICAL
    return TAG_SPELL_SCHOOL.NONE;
}
```

此方法通过检查实体的 SPELLPOWER_X tag 来判断其法术学派归属。优先级：通用 SPELLPOWER 返回 NONE，各学派按顺序检查。这意味着一个同时具有 SPELLPOWER 和 SPELLPOWER_ARCANE 的实体会被归类为"通用法强"而非"奥术法强"。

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

此方法判断实体是否具有任何形式的法强属性（通用或学派专用）。任一 SPELLPOWER_X tag 存在即为 true。

### RewindGameSpellController.cs — tag 保留列表（行：212）

```csharp
GAME_TAG.SPELLPOWER_ARCANE,
```

SPELLPOWER_ARCANE 被列入 RewindGameSpellController 的 tag 保留列表。当游戏状态回滚（rewind）时，此 tag 需要被保留——说明法强标记在 game state 回滚中有特殊处理需求。

### TooltipPanelManager.cs — spellpowerTags 数组（行：2413）

```csharp
private static readonly GAME_TAG[] spellpowerTags = new GAME_TAG[]
{
    GAME_TAG.SPELLPOWER,
    GAME_TAG.SPELLPOWER_ARCANE,
    GAME_TAG.SPELLPOWER_FIRE,
    // ... FROST, NATURE, HOLY, SHADOW, FEL, PHYSICAL
};
```

TooltipPanelManager 维护了一个 spellpowerTags 数组，用于渲染卡牌的关键词提示面板。此数组告诉 UI 系统：持有这些 tag 的卡牌需要显示法强相关的关键词提示。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLPOWER | 192 | 通用法强标记，优先级高于学派法强（在 GetSpellPowerSchool 中最先检查） |
| SPELLPOWER_FIRE | 1946 | 同系列——火焰学派标记 |
| SPELLPOWER_FROST | 1947 | 同系列——冰霜学派标记 |
| SPELLPOWER_NATURE | 1948 | 同系列——自然学派标记 |
| SPELLPOWER_HOLY | 1949 | 同系列——神圣学派标记 |
| SPELLPOWER_SHADOW | 1950 | 同系列——暗影学派标记 |
| SPELLPOWER_FEL | 1951 | 同系列——邪能学派标记 |
| SPELLPOWER_PHYSICAL | 1952 | 同系列——物理学派标记 |
| CURRENT_SPELLPOWER_ARCANE | 1936 | 运行时累加值——SPELLPOWER_ARCANE 是标记（此随从提供奥术法强），CURRENT_SPELLPOWER_ARCANE 是运行时累加值（玩家当前奥术法强总和） |

## 值语义

**类型**：布尔标记

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 实体不提供奥术法强 |
| 1 | 实体提供奥术法术伤害加成 |

**dbf**：CARD_TAG.json 中 64 条记录（64 张不同卡牌），tagValue 均为 1。其中 52 条为 isReferenceTag。KEYWORD_TEXT.json 中 1 条关键词文本记录（m_ID=101, `GLOBAL_KEYWORD_SPELLPOWER_ARCANE`），用于游戏内 UI 显示。
