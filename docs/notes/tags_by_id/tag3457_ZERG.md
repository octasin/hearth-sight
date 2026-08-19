# ZERG (3457)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 4 files, 7 call sites
> `_query_dbf_tag.py` -> 47 records (CARD_TAG.json 46 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` -> 46 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记卡牌属于 Zerg（异虫）阵营。Zerg 是炉石传说 Starcraft 联动迷你系列中的三大阵营之一（与 Terran、Protoss 并列）。这是一个阵营/派系（faction）tag，与之前的加基森帮派 tag（GRIMY_GOONS / KABAL / JADE_LOTUS）功能相同。

客户端消费在四个层面：

1. **实体阵营判断**（`EntityBase.HasFaction()`）：将 ZERG 与 TERRAN、PROTOSS 以及加基森三大帮派并列作为阵营检查——只要实体有其中任一 tag 就认为"有阵营"。

2. **阵营颜色映射**（`CardColorSwitcher`）：为 Zerg 派系分配专属卡牌颜色（`TYPE_ZERG`），影响卡牌边框和视觉风格。

3. **关键词提示面板**（`TooltipPanelManager`）：在多职业（multi-class）卡牌上，Zerg 阵营 tag 被识别为需要显示特殊阵营提示面板的触发条件；`SetupKeywordPanelFactionMultiClass` 中为 Zerg 设置专属关键词标题和描述文本（`GLOBAL_KEYWORD_ZERG_MULTI`）。

4. **有效阵营列表**（`Actor.VALID_FACTIONS`）：ZERG 被列入 Actor 类的有效阵营静态列表（与 TERRAN、PROTOSS、加基森三帮并列）。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——46 张卡牌带有此 tag。另有 KEYWORD_TEXT 记录（m_ID 待查）定义 GLOBAL_KEYWORD_ZERG 文本映射。写入方推测在 dbf 中静态配置，客户端仅读取。

### 生命周期

卡牌在 dbf 中静态配置。客户端在关键词提示渲染、卡牌颜色切换、阵营判断时读取。

## 代码引用

### EntityBase.cs — `HasFaction()`（行：1060-1063）

```csharp
public bool HasFaction()
{
    return this.HasTag(GAME_TAG.PROTOSS) || this.HasTag(GAME_TAG.TERRAN) || this.HasTag(GAME_TAG.ZERG) || this.HasTag(GAME_TAG.GRIMY_GOONS) || this.HasTag(GAME_TAG.KABAL) || this.HasTag(GAME_TAG.JADE_LOTUS);
}
```

判断实体是否有阵营属性的通用方法。六大阵营（三新三旧）并列检查。

### Actor.cs — `VALID_FACTIONS` 列表（行：8545-8553）

```csharp
protected readonly List<GAME_TAG> VALID_FACTIONS = new List<GAME_TAG>
{
    GAME_TAG.GRIMY_GOONS,
    GAME_TAG.KABAL,
    GAME_TAG.JADE_LOTUS,
    GAME_TAG.ZERG,
    GAME_TAG.TERRAN,
    GAME_TAG.PROTOSS
};
```

Actor 类维护的有效阵营列表，用于阵营相关的 Actor 逻辑（推测用于卡牌视觉样式选择）。

### CardColorSwitcher.cs — 阵营颜色映射（行：135-155）

```csharp
public static CardColorSwitcher.FactionColorType GetFactionColorTypeForTag(GAME_TAG tag)
{
    CardColorSwitcher.FactionColorType result = CardColorSwitcher.FactionColorType.TYPE_GENERIC;
    if (tag <= GAME_TAG.ZERG)
    {
        switch (tag)
        {
        case GAME_TAG.GRIMY_GOONS:
            return CardColorSwitcher.FactionColorType.TYPE_GRIMY_GOONS;
        case GAME_TAG.JADE_LOTUS:
            return CardColorSwitcher.FactionColorType.TYPE_JADE_LOTUS;
        case GAME_TAG.KABAL:
            return CardColorSwitcher.FactionColorType.TYPE_KABAL;
        default:
            if (tag == GAME_TAG.ZERG)
            {
                return CardColorSwitcher.FactionColorType.TYPE_ZERG;
            }
            break;
        }
    }
```

根据阵营 tag 返回对应的颜色类型。ZERG 枚举值小于等于 ZERG 的检查将 Zerg 放在 switch 的 default 分支中（因 ZERG 的数值顺序），返回 `TYPE_ZERG` 颜色。

### TooltipPanelManager.cs — 阵营多职业关键词提示（行：2017）

```csharp
if (!entityBase.IsHeroPower() && (tag == GAME_TAG.PROTOSS || tag == GAME_TAG.TERRAN || tag == GAME_TAG.ZERG || tag == GAME_TAG.GRIMY_GOONS || tag == GAME_TAG.JADE_LOTUS || tag == GAME_TAG.KABAL) && entityBase.IsMultiClass() && SceneMgr.Get().GetMode() != SceneMgr.Mode.COLLECTIONMANAGER)
{
    this.SetupKeywordPanelFactionMultiClass(tag, entityBase);
    return true;
}
```

当实体具有阵营 tag 且为多职业时，触发阵营专用多职业提示面板。仅在非 CollectionManager 场景中展示（对战/酒馆）。

### TooltipPanelManager.cs — `SetupKeywordPanelFactionMultiClass()` 中 ZERG 分支（行：2115-2122）

```csharp
default:
    if (tag == GAME_TAG.ZERG)
    {
        headline = GameStrings.Get("GLOBAL_KEYWORD_ZERG_MULTI");
        description = GameStrings.Format("GLOBAL_KEYWORD_ZERG_MULTI_TEXT", new object[]
        {
            list.Count
        });
    }
    break;
```

为 Zerg 阵营加载多职业提示面板的标题和描述文本。

### GAME_TAG.cs — 枚举定义（行：1493）

```csharp
ZERG = 3457,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TERRAN | 3458 | 并列的星海阵营 tag——Terran（人族）。GAME_TAG.cs 行 1495（隐式赋值） |
| PROTOSS | 3469 | 并列的星海阵营 tag——Protoss（神族） |
| GRIMY_GOONS | 482 | 加基森帮派阵营 tag——同一 `HasFaction()` 方法中并列检查 |
| KABAL | 484 | 加基森帮派阵营 tag。GAME_TAG.cs 行 1315（隐式赋值） |
| JADE_LOTUS | 483 | 加基森帮派阵营 tag。GAME_TAG.cs 行 1313（隐式赋值） |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非 Zerg 阵营卡牌 |
| 1 | Zerg（异虫）阵营卡牌——使用 Zerg 专属颜色和关键词提示 |

### dbf 记录

46 张卡牌在 CARD_TAG 中配置此 tag。1 条 KEYWORD_TEXT 记录定义 Zerg 关键词文本。
