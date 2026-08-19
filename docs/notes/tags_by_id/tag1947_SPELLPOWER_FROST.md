# SPELLPOWER_FROST (1947)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 4 call sites
> `_query_dbf_tag.py` → 58 records (CARD_TAG.json 57 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` → 57 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

SPELLPOWER_FROST 是一个**标记 tag**——它标记一个实体（通常是随从）具有"冰霜法术伤害"属性。与 `CURRENT_SPELLPOWER_FROST`（tag 1938，运行时累加值）不同，SPELLPOWER_FROST 是卡牌本身的静态属性，表示"此随从提供冰霜法强"。

当一张卡牌的 dbf 数据中配置了 `SPELLPOWER_FROST = 1`，游戏会在多个层面使用此标记：
- `GetSpellPowerSchool()` 通过检查实体身上有哪些 SPELLPOWER_X tag 来判断该实体属于哪个法术学派
- `HasSpellPower()` 将此 tag 纳入"是否具有法强"的综合判断
- 卡牌重放（rewind）系统将其列入需要保留的 tag 列表
- TooltipPanelManager 将其纳入法强关键词提示的 tag 数组

### 值的来源

值由 dbf 静态配置——卡牌在 CARD_TAG 中设定 `SPELLPOWER_FROST = 1`（所有 57 条记录的 tagValue 均为 1）。KEYWORD_TEXT 中有一条记录定义了此 tag 的游戏内文本。

### 生命周期

此 tag 是卡牌的静态属性，对局中通常不变。当随从进场时此 tag 已存在，当随从离场时随之移除。与运行时的 CURRENT_SPELLPOWER_FROST 不同，此 tag 不会因光环效果而增减。

## 代码引用

### EntityBase.cs — `GetSpellPowerSchool()`（行：716）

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
    if (this.HasTag(GAME_TAG.SPELLPOWER_FROST))
    {
        return TAG_SPELL_SCHOOL.FROST;
    }
    // ... NATURE, HOLY, SHADOW, FEL, PHYSICAL
    return TAG_SPELL_SCHOOL.NONE;
}
```

通过检查实体的 SPELLPOWER_X tag 判断法术学派归属。通用 SPELLPOWER 优先级最高（返回 NONE），各学派按代码顺序检查。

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

判断实体是否具有任何形式的法强属性。

### RewindGameSpellController.cs — tag 保留列表（行：214）

```csharp
GAME_TAG.SPELLPOWER_FROST,
```

SPELLPOWER_FROST 被列入 game state 回滚时的 tag 保留列表。

### TooltipPanelManager.cs — spellpowerTags 数组（行：2415）

```csharp
private static readonly GAME_TAG[] spellpowerTags = new GAME_TAG[]
{
    GAME_TAG.SPELLPOWER,
    GAME_TAG.SPELLPOWER_ARCANE,
    GAME_TAG.SPELLPOWER_FIRE,
    GAME_TAG.SPELLPOWER_FROST,
    // ... NATURE, HOLY, SHADOW, FEL, PHYSICAL
};
```

TooltipPanelManager 的 spellpowerTags 数组用于渲染卡牌的关键词提示面板。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLPOWER | 192 | 通用法强标记，优先级高于学派法强 |
| SPELLPOWER_ARCANE | 1945 | 同系列——奥术学派标记 |
| SPELLPOWER_FIRE | 1946 | 同系列——火焰学派标记 |
| SPELLPOWER_NATURE | 1948 | 同系列——自然学派标记 |
| SPELLPOWER_HOLY | 1949 | 同系列——神圣学派标记 |
| SPELLPOWER_SHADOW | 1950 | 同系列——暗影学派标记 |
| SPELLPOWER_FEL | 1951 | 同系列——邪能学派标记 |
| SPELLPOWER_PHYSICAL | 1952 | 同系列——物理学派标记 |
| CURRENT_SPELLPOWER_FROST | 1938 | 运行时累加值——SPELLPOWER_FROST 是标记（此随从提供冰霜法强），CURRENT_SPELLPOWER_FROST 是运行时累加值 |

## 值语义

**类型**：布尔标记

| 值 | 含义 |
|----|------|
| 0 或无此 tag | 实体不提供冰霜法强 |
| 1 | 实体提供冰霜法术伤害加成 |

**dbf**：CARD_TAG.json 中 57 条记录（57 张不同卡牌），tagValue 均为 1（42 条 isReferenceTag，23 条 isPowerKeywordTag）。KEYWORD_TEXT.json 中 1 条关键词文本记录（m_ID=103, `GLOBAL_KEYWORD_SPELLPOWER_FROST`），tooltipInitOrder=18000。
