# SPELLPOWER (192)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 5 files, 6 call sites
> `_query_dbf_tag.py` → 208 records (CARD_TAG 206 + KEYWORD_TEXT 1 + SUBSET_RULE 1) | `_query_card_tag.py` → 206 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

SPELLPOWER 是炉石核心关键词 tag，标记一个实体拥有"法术伤害 +N"能力。此 tag 本身是布尔标记（存在即有此关键词），不存储数值——实际的增伤数值由 `CURRENT_SPELLPOWER_BASE`（291）等 tag 存储。

客户端通过此 tag 做四件事：

1. **实时法术伤害状态更新**（Entity.cs）：当 SPELLPOWER tag 变化时，立即调用 `SetRealTimeHasSpellpower()` 更新实时法术伤害状态，无需等待完整实体刷新。这是核心的实时更新路径。

2. **法术派系判断**（EntityBase.cs）：`GetSpellPowerSchool()` 优先检查 SPELLPOWER（通用法术伤害）→ 返回 NONE（无特定派系）。若没有通用 SPELLPOWER，再逐个检查派系专属的 SPELLPOWER_ARCANE/FIRE/...  tag。通用 SPELLPOWER 优先级最高。

3. **关键词面板显示**（TooltipPanelManager.cs + TutorialKeywordManager.cs）：SPELLPOWER 是 `spellpowerTags` 数组的首个元素，用于 tooltip 的法术伤害关键词面板渲染。在教程模式下，它也驱动关键词教学面板。

4. **游戏回放追踪**（RewindGameSpellController.cs）：SPELLPOWER 在回放系统中被列入关键词 tag 追踪列表，确保回放时正确重放与法术伤害相关的法术效果。

写入由服务端控制——服务端根据卡牌定义和光环效果决定实体是否有 SPELLPOWER tag。客户端仅读取和使用。

## 代码引用

### Entity.cs — 实时 tag 变化处理（行 167-170）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/Entity.cs
if (tag == GAME_TAG.SPELLPOWER)                          // line 167
{
    this.SetRealTimeHasSpellpower(change.Value);          // line 169
    return;
}
```

**消费模式**：`==` 枚举比较 — SPELLPOWER tag 的实时变化触发 `SetRealTimeHasSpellpower()`，立即更新法术伤害 UI 指示器，无需等待完整的服务器实体刷新。

### EntityBase.cs — GetSpellPowerSchool() 法术派系查询（行 702-741）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/EntityBase.cs
public TAG_SPELL_SCHOOL GetSpellPowerSchool()
{
    if (this.HasTag(GAME_TAG.SPELLPOWER))                // line 704
    {
        return TAG_SPELL_SCHOOL.NONE;
    }
    if (this.HasTag(GAME_TAG.SPELLPOWER_ARCANE))
    {
        return TAG_SPELL_SCHOOL.ARCANE;
    }
    // ... SPELLPOWER_FIRE, FROST, NATURE, HOLY, SHADOW, FEL, PHYSICAL ...
    return TAG_SPELL_SCHOOL.NONE;
}
```

**消费模式**：`HasTag(GAME_TAG.SPELLPOWER)` — 通用法术伤害优先级最高。若实体有通用 SPELLPOWER，法术伤害对所有派系生效（NONE）。若没有，逐个检查派系专属 SPELLPOWER tag。

### EntityBase.cs — HasSpellPower() 布尔查询（行 744-747）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/EntityBase.cs
public bool HasSpellPower()
{
    return this.HasTag(GAME_TAG.SPELLPOWER) ||            // line 746
        this.HasTag(GAME_TAG.SPELLPOWER_ARCANE) ||
        this.HasTag(GAME_TAG.SPELLPOWER_FIRE) ||
        // ... all school-specific SPELLPOWER tags ...
        this.HasTag(GAME_TAG.SPELLPOWER_PHYSICAL);
}
```

**消费模式**：`HasTag` — 检查实体是否有任何类型的法术伤害 tag。这是最广泛使用的查询方法，被伤害计算系统调用来判断是否施加法术伤害加成。

### RewindGameSpellController.cs — 回放关键词追踪（行 204）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/RewindGameSpellController.cs
GAME_TAG[] array = new GAME_TAG[]
{
    // ... DEATHRATTLE, LIFESTEAL, TRIGGER_VISUAL, POISONOUS, BATTLECRY ...
    GAME_TAG.SPELLPOWER,                                 // line 204
    GAME_TAG.RUSH,
    // ... SPELLPOWER_ARCANE, SPELLPOWER_FIRE, ... (all school variants) ...
};
```

**消费模式**：SPELLPOWER 被列入回放系统追踪的关键词 tag 数组，确保游戏回放/倒带时法术伤害的视觉效果能正确重现。

### TooltipPanelManager.cs — 关键词 tooltip 面板（行 2410-2421）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/TooltipPanelManager.cs
private static readonly GAME_TAG[] spellpowerTags = new GAME_TAG[]
{
    GAME_TAG.SPELLPOWER,                                 // line 2412
    GAME_TAG.SPELLPOWER_ARCANE,
    GAME_TAG.SPELLPOWER_FIRE,
    GAME_TAG.SPELLPOWER_FROST,
    GAME_TAG.SPELLPOWER_NATURE,
    GAME_TAG.SPELLPOWER_HOLY,
    GAME_TAG.SPELLPOWER_SHADOW,
    GAME_TAG.SPELLPOWER_FEL,
    GAME_TAG.SPELLPOWER_PHYSICAL
};
```

**消费模式**：静态数组定义，SPELLPOWER 为首个元素。TooltipPanelManager 用此数组批量收集实体的所有法术伤害 tag，在鼠标悬停时渲染 keyword tooltip 面板。

### TutorialKeywordManager.cs — 教程关键词面板（行 106-121）

```csharp
// D:/code/hearthstone/knowledge/game/Assembly-CSharp/TutorialKeywordManager.cs
private void SetUpPanels(EntityBase entityInfo)
{
    this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.TAUNT);
    this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.STEALTH);
    this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.DIVINE_SHIELD);
    this.SetupKeywordPanelIfNecessary(entityInfo, GAME_TAG.SPELLPOWER);  // line 111
    // ... other keywords ...
}
```

**消费模式**：教程模式下，SPELLPOWER 是核心教学关键词之一，调用 `SetupKeywordPanelIfNecessary` 创建法术伤害的教学 tooltip 面板。

### GAME_TAG.cs — 枚举定义

```csharp
SPELLPOWER = 192,
```

## 值语义

| 维度 | 说明 |
|------|------|
| 类型 | int（布尔语义——存在即为有法术伤害关键词） |
| 值域 | CARD_TAG 中全部 206 条记录值为 1 |
| 数值存储 | SPELLPOWER tag 本身不存数值——法术伤害的具体数值由 `CURRENT_SPELLPOWER` 存储 |
| 写入方 | 服务端根据卡牌定义和光环效果写入。客户端不写入 |
| 生命周期 | 卡牌在场时持续存在，受光环和效果影响可能动态变化 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 206 | 全部值为 1。isReferenceTag: 104, isPowerKeywordTag: 108 |
| KEYWORD_TEXT | 1 | 关键词文本键名：`GLOBAL_KEYWORD_SPELLPOWER`，tooltip 初始化顺序 15000 |
| SUBSET_RULE | 1 | 子集规则引用（subsetId=2953, value=1） |

206 张卡牌在 CARD_TAG 中有 SPELLPOWER=1 的静态配置。另有 108 条 isPowerKeywordTag，表示在 power 脚本中动态赋予法术伤害关键词（非静态 CARD_TAG 配置）。

## 关联 tag

SPELLPOWER 与大量派系专属法术伤害 tag 和数值 tag 构成关联网络：

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SPELLPOWER_ARCANE | 1945 | 奥术派系专属法术伤害。GetSpellPowerSchool/HasSpellPower/TooltipPanelManager 中的同级条件 |
| SPELLPOWER_FIRE | 1946 | 火焰派系专属 |
| SPELLPOWER_FROST | 1947 | 冰霜派系专属 |
| SPELLPOWER_NATURE | 1948 | 自然派系专属 |
| SPELLPOWER_HOLY | 1949 | 神圣派系专属 |
| SPELLPOWER_SHADOW | 1950 | 暗影派系专属 |
| SPELLPOWER_FEL | 1951 | 邪能派系专属 |
| SPELLPOWER_PHYSICAL | 1952 | 物理派系专属 |
| CURRENT_SPELLPOWER_BASE | 291 | 基础法术伤害数值（不含光环加成），在 RewindGameSpellController 中与 SPELLPOWER 同组追踪 |
