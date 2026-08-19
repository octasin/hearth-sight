# CLASS (199)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 8 files, 10 call sites
> `_query_dbf_tag.py` → 30438 records (CARD_TAG 29884 + SUBSET_RULE 554) | `_query_card_tag.py` → 29884 cards

## 机制

CLASS 是卡牌的职业归属标记，值为 `TAG_CLASS` 枚举。决定卡牌属于哪个职业（德鲁伊、法师等），影响卡组构筑合法性和职业卡识别（推测）——从代码中可验证的是职业读取和分类，构筑/发现的具体使用方未在当前代码引用中展示。

实体通过 `GetTag(GAME_TAG.CLASS)` 读取职业，返回 `TAG_CLASS` 枚举值。`IsNeutralImbueAdjacentCard` 属性正是基于 CLASS 判断实体是否为中立 Imbue 相邻卡牌（CLASS == 12 即 NEUTRAL）。`GetTagClassFromCardDbId()` 通过 dbf 索引直接查询某卡牌 dbId 的职业，用于脱离实体上下文的职业查询。

### 值的来源

值由 dbf 静态配置（每张卡牌的 CARD_TAG 中预设），通过 `GameDbf.GetIndex().GetCardTagValue(cardDbId, GAME_TAG.CLASS)` 读取。运行时 `SetTag` 用于特殊场景：英雄替换时从旧英雄继承职业（Player.SetHero 中 `KEEP_HERO_CLASS` 保护逻辑），以及 Zilliax 自定义套牌预览中强制设为 NEUTRAL（12）。

Zilliax 的两处 SetTag 都在构建预览用的 entityDef——`ZilliaxDeckSideboardTray` 展示已保存版本，`ZilliaxSideboardDeck` 构建动态 Zilliax 实体。两者都将 CLASS 设为 12（NEUTRAL），使预览卡牌不显示特定职业边框。

### 生命周期

卡牌创建时从 dbf 读取初始值（静态，对局中不变）。英雄替换时可能被 `SetHero` 覆盖（从旧英雄继承）。Zilliax 预览场景中临时设为 NEUTRAL，仅作用于预览实体（非对局实体）。

## 代码引用

### EntityBase.cs — `GetClasses()`（行：1023）

```csharp
// classes 缓存重建
uint num = (uint)this.GetTag(GAME_TAG.MULTIPLE_CLASSES);
if (num == 0U)
{
    TAG_CLASS tag = (TAG_CLASS)this.GetTag(GAME_TAG.CLASS);
    if (tag != TAG_CLASS.INVALID)
    {
        classes.Add(tag);
        return;
    }
}
```

读取 CLASS tag 并转为 `TAG_CLASS` 枚举，作为单职业实体的职业来源。如果 `MULTIPLE_CLASSES` 为 0，则直接用 CLASS 填充职业列表。

### EntityBase.cs — `IsNeutralImbueAdjacentCard` 属性（行：1338）

```csharp
public bool IsNeutralImbueAdjacentCard
{
    get
    {
        return this.GetTag(GAME_TAG.CLASS) == 12 && this.GetTag(GAME_TAG.CARES_ABOUT_IMBUE_CARDS) != 0;
    }
}
```

通过 CLASS == 12（NEUTRAL）+ CARES_ABOUT_IMBUE_CARDS 组合判断卡片是否为"关心 Imbue 卡牌的中立卡"。这是 CLASS tag 与机制 tag 联动的典型模式。

### GameUtils.cs — `GetTagClassFromCardDbId()`（行：668）

```csharp
public static TAG_CLASS GetTagClassFromCardDbId(int cardDbId)
{
    return (TAG_CLASS)GameDbf.GetIndex().GetCardTagValue(cardDbId, GAME_TAG.CLASS);
}
```

脱离实体上下文，通过 dbf 索引直接查询卡牌职业。用于不需要实例化实体的场景（如卡组验证、卡牌浏览）。

### Player.cs — `SetHero()`（行：453）

```csharp
public virtual void SetHero(Entity hero)
{
    if (this.m_hero != null && hero != null && hero.HasTag(GAME_TAG.KEEP_HERO_CLASS))
    {
        hero.SetTag(GAME_TAG.CLASS, this.m_hero.GetTag(GAME_TAG.CLASS));
        hero.SetTag(GAME_TAG.MULTIPLE_CLASSES, this.m_hero.GetTag(GAME_TAG.MULTIPLE_CLASSES));
    }
    this.m_hero = hero;
    ...
}
```

英雄替换时：若新英雄有 `KEEP_HERO_CLASS`（如英雄牌"保留职业"），从旧英雄复制 CLASS 和 MULTIPLE_CLASSES 到新英雄。这是 CLASS 在运行时唯一会被 SetTag 覆盖的核心路径。

### Card.cs — tag 比较逻辑（行：3038, 3042）

```csharp
if (tag <= GAME_TAG.CLASS)
{
    if (tag != GAME_TAG.STEALTH)
    {
        if (tag != GAME_TAG.CLASS)
        {
            goto IL_A24;
        }
    }
    else
    {
```

在 Card 类中，CLASS 作为 tag 比较链的一环出现。此处的比较逻辑用于判断 tag 是否需要特殊处理。

### Tags.cs — switch 分支（行：46）

```csharp
switch (game_TAG)
{
case GAME_TAG.NEXT_STEP:
    goto IL_DC;
case GAME_TAG.CLASS:
    goto IL_150;
case GAME_TAG.CARDRACE:
    goto IL_17E;
...
```

在 tag 处理 switch 语句中，CLASS 被引导到特定处理逻辑 `IL_150`。具体处理内容在 IL 级别，C# 源码中不可直接阅读。

### ZilliaxDeckSideboardTray.cs — 预览构建（行：265）

```csharp
map[GAME_TAG.ZILLIAX_CUSTOMIZABLE_SAVED_VERSION] = 1;
map[GAME_TAG.CLASS] = 12;
entityDef.SetTags(map);
```

Zilliax 侧板（已保存版本）预览中，CLASS 被强制设为 12（NEUTRAL），使预览卡牌显示为中立职业。

### ZilliaxSideboardDeck.cs — 动态预览（行：391）

```csharp
map[GAME_TAG.MODULAR_ENTITY_PART_2] = ((list.Count > 1) ? GameUtils.TranslateCardIdToDbId(list[1].GetCardId(), false) : 0);
map[GAME_TAG.CLASS] = 12;
this.DynamicZilliaxDef.SetTags(map);
```

Zilliax 动态构建预览中，CLASS 同样被设为 12（NEUTRAL）。与 ZilliaxDeckSideboardTray 用途一致——预览展示中立职业外观。

### GameDbfIndex.cs — 硬编码示例卡牌（行：1026）

```csharp
Dictionary<GAME_TAG, int> dictionary = new Dictionary<GAME_TAG, int>();
dictionary.Add(GAME_TAG.CARD_SET, 7);
dictionary.Add(GAME_TAG.CARDTYPE, 4);
dictionary.Add(GAME_TAG.CLASS, 4);
dictionary.Add(GAME_TAG.RARITY, 4);
dictionary.Add(GAME_TAG.FACTION, 3);
```

在 `GameDbfIndex` 中创建占位卡牌记录（"有人记得发布这张卡"的 placeholder），CLASS 设为 4（MAGE）。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 29884 | 几乎所有卡牌都有 CLASS 配置；值分布 1-14 |
| SUBSET_RULE | 多个 | 用于子集规则中的职业过滤（未在代码引用中展示） |

CARD_TAG 中 CLASS 值均为 `TAG_CLASS` 枚举数值：

| TAG_CLASS | 值 | CARD_TAG 记录数 |
|-----------|----|-----------------|
| INVALID | 0 | - |
| DEATHKNIGHT | 1 | 886 |
| DRUID | 2 | 1703 |
| HUNTER | 3 | 1569 |
| MAGE | 4 | 1534 |
| PALADIN | 5 | 1549 |
| PRIEST | 6 | 1175 |
| ROGUE | 7 | 1442 |
| SHAMAN | 8 | 1402 |
| WARLOCK | 9 | 1485 |
| WARRIOR | 10 | 1520 |
| DREAM | 11 | 16 |
| NEUTRAL | 12 | 14621 |
| WHIZBANG | 13 | 3 |
| DEMONHUNTER | 14 | 979 |

NEUTRAL（值 12）是数量最多的职业（14621 条），符合"中立卡数量 > 职业卡"的预期。isReferenceTag 全为 0，isPowerKeywordTag 全为 0。

## 值语义

**类型**：枚举（TAG_CLASS）

| 值 | 含义 | 来源 |
|----|------|------|
| 1 | DEATHKNIGHT | TAG_CLASS.cs 枚举 |
| 2 | DRUID | TAG_CLASS.cs 枚举 |
| 3 | HUNTER | TAG_CLASS.cs 枚举 |
| 4 | MAGE | TAG_CLASS.cs 枚举 |
| 5 | PALADIN | TAG_CLASS.cs 枚举 |
| 6 | PRIEST | TAG_CLASS.cs 枚举 |
| 7 | ROGUE | TAG_CLASS.cs 枚举 |
| 8 | SHAMAN | TAG_CLASS.cs 枚举 |
| 9 | WARLOCK | TAG_CLASS.cs 枚举 |
| 10 | WARRIOR | TAG_CLASS.cs 枚举 |
| 11 | DREAM | TAG_CLASS.cs 枚举 |
| 12 | NEUTRAL | TAG_CLASS.cs 枚举 + 代码验证（IsNeutralImbueAdjacentCard 将 CLASS==12 识别为中立） |
| 13 | WHIZBANG | TAG_CLASS.cs 枚举 |
| 14 | DEMONHUNTER | TAG_CLASS.cs 枚举 |
| 0 | INVALID | TAG_CLASS.cs 枚举（默认值，无职业） |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MULTIPLE_CLASSES | 476 | 与 CLASS 共存于 GetClasses()：MULTIPLE_CLASSES=0 时使用 CLASS 单值，否则用 MULTIPLE_CLASSES 的位掩码 |
| KEEP_HERO_CLASS | 3382 | 触发 CLASS 运行时继承——英雄替换时若新英雄有 KEEP_HERO_CLASS，从旧英雄复制 CLASS |
| CARES_ABOUT_IMBUE_CARDS | 3692 | 与 CLASS==12 联合判断 IsNeutralImbueAdjacentCard |
| CARDTYPE | 202 | GetTagClassFromCardDbId 的同一调用者（GameDbfIndex placeholder）中并列配置 |
| CARD_SET | 183 | GameDbfIndex 中并列配置 |
| RARITY | 203 | GameDbfIndex 中并列配置 |
| FACTION | 201 | GameDbfIndex 中并列配置 |
