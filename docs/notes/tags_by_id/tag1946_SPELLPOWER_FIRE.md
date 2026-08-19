# SPELLPOWER_FIRE (1946)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 73 records (CARD_TAG.json 72 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` → 72 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

SPELLPOWER_FIRE 是一个**标记 tag**——它标记一个实体（通常是随从）具有"火焰法术伤害"属性。与 `CURRENT_SPELLPOWER_FIRE`（tag 1937，运行时累加值）不同，SPELLPOWER_FIRE 是卡牌本身的静态属性，表示"此随从提供火焰法强"。

当一张卡牌的 dbf 数据中配置了 `SPELLPOWER_FIRE = 1`，游戏会在多个层面使用此标记：
- `GetSpellPowerSchool()` 通过检查实体身上有哪些 SPELLPOWER_X tag 来判断该实体属于哪个法术学派
- `HasSpellPower()` 将此 tag 纳入"是否具有法强"的综合判断
- 卡牌重放（rewind）系统将其列入需要保留的 tag 列表
- TooltipPanelManager 将其纳入法强关键词提示的 tag 数组

### 值的来源

值由 dbf 静态配置——卡牌在 CARD_TAG 中设定 `SPELLPOWER_FIRE = 1`（所有 72 条记录的 tagValue 均为 1）。KEYWORD_TEXT 中有一条记录定义了此 tag 的游戏内文本。

### 生命周期

此 tag 是卡牌的静态属性，对局中通常不变。当随从进场时此 tag 已存在，当随从离场时随之移除。与运行时的 CURRENT_SPELLPOWER_FIRE 不同，此 tag 不会因光环效果而增减。

## 代码引用

### EntityBase.cs — `GetSpellPowerSchool()`（行：712）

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

此方法通过检查实体的 SPELLPOWER_X tag 来判断其法术学派归属。SPELLPOWER_FIRE 在 SPELLPOWER 和 SPELLPOWER_ARCANE 之后检查——返回 FIRE 学派。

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

判断实体是否具有任何形式的法强属性。SPELLPOWER_FIRE 是其中一种。

### RewindGameSpellController.cs — tag 保留列表（行：213）

```csharp
GAME_TAG.SPELLPOWER_FIRE,
```

SPELLPOWER_FIRE 被列入 game state 回滚时的 tag 保留列表。

### TooltipPanelManager.cs — spellpowerTags 数组（行：2414）

```csharp
private static readonly GAME_TAG[] spellpowerTags = new GAME_TAG[]
{
    GAME_TAG.SPELLPOWER,
    GAME_TAG.SPELLPOWER_ARCANE,
    GAME_TAG.SPELLPOWER_FIRE,
    // ... FROST, NATURE, HOLY, SHADOW, FEL, PHYSICAL
};
```

TooltipPanelManager 的 spellpowerTags 数组用于驱动法强关键词提示的 UI 显示。持有 SPELLPOWER_FIRE 的卡牌会在 tooltip 中显示火焰法强关键词。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLPOWER | 192 | 通用法强标记，优先级高于学派法强（在 GetSpellPowerSchool 中最先检查） |
| SPELLPOWER_ARCANE | 1945 | 同系列——奥术学派标记 |
| SPELLPOWER_FROST | 1947 | 同系列——冰霜学派标记 |
| SPELLPOWER_NATURE | 1948 | 同系列——自然学派标记 |
| SPELLPOWER_HOLY | 1949 | 同系列——神圣学派标记 |
| SPELLPOWER_SHADOW | 1950 | 同系列——暗影学派标记 |
| SPELLPOWER_FEL | 1951 | 同系列——邪能学派标记 |
| SPELLPOWER_PHYSICAL | 1952 | 同系列——物理学派标记 |
| CURRENT_SPELLPOWER_FIRE | 1937 | 运行时累加值——SPELLPOWER_FIRE 是标记（此随从提供火焰法强），CURRENT_SPELLPOWER_FIRE 是运行时的累加值 |

## 值语义

**类型**：布尔标记

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 实体不提供火焰法强 |
| 1 | 实体提供火焰法术伤害加成 |

**dbf**：CARD_TAG.json 中 72 条记录（72 张不同卡牌），tagValue 均为 1。其中 51 条为 isReferenceTag，29 条为 isPowerKeywordTag。KEYWORD_TEXT.json 中 1 条关键词文本记录（m_ID=102, `GLOBAL_KEYWORD_SPELLPOWER_FIRE`），用于游戏内 UI 显示。
