# SPELL_SCHOOL (1635)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 5 call sites
> `_query_dbf_tag.py` → 4030 records (CARD_TAG 3967 + SUBSET_RULE 63) | `_query_card_tag.py` → 3967 cards

## 机制

指定卡牌的法术派系（spell school）。类型为 `TAG_SPELL_SCHOOL` 枚举，决定法术的派系归属和相关的游戏机制交互（如派系加成、派系免疫等）。

客户端中有四个消费点：

1. **饰品（trinket）等级判定**：`Actor.cs` 的 `GetTrinketLevel()` 方法通过 SPELL_SCHOOL 值判定酒馆战棋饰品等级——值为 `LESSER_TRINKET`(11) 或 `GREATER_TRINKET`(12) 时，配合 `IsBattlegroundTrinket()` 确认该卡牌为酒馆战棋饰品。

2. **卡牌名称显示**：`Actor.cs` 行 5942 检查实体是否有 SPELL_SCHOOL tag（布尔判断），用于控制卡牌名称文本的显示逻辑。

3. **种族文本显示**：`EntityBase.cs` 的 `GetRaceText()` 方法——当实体是法术（`IsSpell()`）且有 SPELL_SCHOOL tag 时，获取其法术派系名称作为显示文本。

4. **派系读取**：`EntityBase.cs` 的 `GetSpellSchool()` 方法直接从 tag 读取 `TAG_SPELL_SCHOOL` 枚举值，供各处调用。

### 值的来源

服务端通过 dbf 卡牌配置下发。CARD_TAG 中有 3967 条记录，值分布覆盖 13 种派系（含 NONE=0 的理论值，实际记录从 1 开始）。SUBSET_RULE 中有 63 条记录，用于按法术派系定义卡牌子集规则。写入方未在客户端代码中。

### 生命周期

卡牌初始化时由服务端设置，对局中不变（法术的派系是静态属性）。客户端仅读取。具体设置时机未在客户端代码中暴露。

## 代码引用

### Actor.cs — `GetTrinketLevel()`（行：5052-5072）

```csharp
private void GetTrinketLevel(out bool isBaconTrinket, out TAG_SPELL_SCHOOL trinketLevel)
{
    if (this.m_entity != null)
    {
        isBaconTrinket = this.m_entity.IsBattlegroundTrinket();
        trinketLevel = this.m_entity.GetTag<TAG_SPELL_SCHOOL>(GAME_TAG.SPELL_SCHOOL);
    }
    else if (this.m_entityDef != null)
    {
        isBaconTrinket = this.m_entityDef.IsBattlegroundTrinket();
        trinketLevel = this.m_entityDef.GetTag<TAG_SPELL_SCHOOL>(GAME_TAG.SPELL_SCHOOL);
    }
    else
    {
        isBaconTrinket = false;
        trinketLevel = TAG_SPELL_SCHOOL.NONE;
    }
    TAG_SPELL_SCHOOL tag_SPELL_SCHOOL = trinketLevel;
    bool flag = tag_SPELL_SCHOOL == TAG_SPELL_SCHOOL.GREATER_TRINKET
        || tag_SPELL_SCHOOL == TAG_SPELL_SCHOOL.LESSER_TRINKET;
    isBaconTrinket = (isBaconTrinket && flag);
    // ...
}
```

读取 SPELL_SCHOOL 枚举值判断是否为酒馆战棋饰品。同时检查 `IsBattlegroundTrinket()` 和派系值是否为 `GREATER_TRINKET`(12) 或 `LESSER_TRINKET`(11)。

### Actor.cs — 卡牌名称显示逻辑（行：5940-5942）

```csharp
if (this.m_entity != null)
{
    num = (this.m_entity.HasTag(GAME_TAG.SPELL_SCHOOL) ? 1 : 0);
}
else
{
    num = ((this.m_entityDef.GetSpellSchool() != TAG_SPELL_SCHOOL.NONE) ? 1 : 0);
}
```

布尔检查：实体是否有 SPELL_SCHOOL tag，用于控制名称显示行为。

### EntityBase.cs — `GetRaceText()`（行：1167-1179）

```csharp
public string GetRaceText(bool delimited = false)
{
    List<TAG_RACE> races = this.GetRaces();
    if ((this.IsMinion() || this.IsBattlegroundTrinket()) && this.GetRaces().Count > 0)
    {
        return this.BuildRaceText(races, delimited);
    }
    if ((this.IsSpell() || this.IsLettuceAbility() || this.IsBaconSpell()) && this.HasTag(GAME_TAG.SPELL_SCHOOL))
    {
        return GameStrings.GetSpellSchoolName(this.GetSpellSchool());
    }
    return "";
}
```

法术卡牌的种族文本实际显示派系名称。当实体为法术且有 SPELL_SCHOOL 时，调用 `GetSpellSchool()` 获取枚举值后转为本地化名称显示。

### EntityBase.cs — `GetSpellSchool()`（行：1301-1304）

```csharp
public TAG_SPELL_SCHOOL GetSpellSchool()
{
    return this.GetTag<TAG_SPELL_SCHOOL>(GAME_TAG.SPELL_SCHOOL);
}
```

从 tag 读取 `TAG_SPELL_SCHOOL` 枚举值。供 `GetRaceText()` 和其他调用方使用。

### GAME_TAG.cs — 枚举定义（行：459）

```csharp
SPELL_SCHOOL = 1635,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_IS_TRINKET | 1492 | GetTrinketLevel() 中与 SPELL_SCHOOL 配合判定酒馆战棋饰品——需同时满足 IsBattlegroundTrinket() 和派系为 LESSER/GREATER_TRINKET |

## 值语义

**类型**：枚举（`TAG_SPELL_SCHOOL`）

| 值 | 含义 | CARD_TAG 记录数 |
|----|------|:---------------:|
| 0 | NONE（无派系） | 0 |
| 1 | ARCANE（奥术） | 378 |
| 2 | FIRE（火焰） | 453 |
| 3 | FROST（冰霜） | 303 |
| 4 | NATURE（自然） | 759 |
| 5 | HOLY（神圣） | 420 |
| 6 | SHADOW（暗影） | 805 |
| 7 | FEL（邪能） | 267 |
| 8 | PHYSICAL_COMBAT（物理战斗） | 1 |
| 9 | TAVERN（酒馆） | 117 |
| 10 | SPELLCRAFT（法术技艺） | 71 |
| 11 | LESSER_TRINKET（小型饰品） | 169 |
| 12 | GREATER_TRINKET（大型饰品） | 178 |
| 13 | UPGRADE（升级） | 46 |

值 1-9 为传统法术派系，值 11-13 推测为酒馆战棋专用（从名称和消费代码 `GetTrinketLevel()` 推断——LESSER_TRINKET/GREATER_TRINKET/UPGRADE）。值 0（NONE）在 CARD_TAG 中无记录——无派系卡牌不设此 tag。值 8（PHYSICAL_COMBAT）仅 1 条记录。
