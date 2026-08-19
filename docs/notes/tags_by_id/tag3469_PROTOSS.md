# PROTOSS (3469)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 4 files, 5 call sites
> `_query_dbf_tag.py` -> 38 records (CARD_TAG.json 37 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` -> 37 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记卡牌属于 Protoss（神族）阵营。Protoss 是炉石传说 Starcraft 联动迷你系列中的三大阵营之一（与 Zerg、Terran 并列）。这是一个阵营/派系（faction）tag，与 ZERG（3457）和 TERRAN（3458）功能对称。

客户端消费在四个层面，与 ZERG 和 TERRAN 共享代码路径。PROTOSS 的枚举值（3469）最大，因此在 `CardColorSwitcher` 中位于最外层的 else 分支：

1. **实体阵营判断**（`EntityBase.HasFaction()`）：PROTOSS 与 TERRAN、ZERG 以及加基森三大帮派并列作为阵营检查。

2. **阵营颜色映射**（`CardColorSwitcher`）：为 Protoss 分配专属颜色（`TYPE_PROTOSS`）。因 PROTOSS 枚举值 > ZERG 且 > TERRAN，位于嵌套的 else-if 最深处。

3. **关键词提示面板**（`TooltipPanelManager`）：Protoss 阵营触发阵营多职业提示面板；`SetupKeywordPanelFactionMultiClass` 中为 Protoss 设置专属关键词文本（`GLOBAL_KEYWORD_PROTOSS_MULTI`）。

4. **有效阵营列表**（`Actor.VALID_FACTIONS`）：PROTOSS 被列入 Actor 类的有效阵营静态列表。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——37 张卡牌带有此 tag。另有 KEYWORD_TEXT 记录定义 GLOBAL_KEYWORD_PROTOSS 文本映射。写入方推测在 dbf 中静态配置，客户端仅读取。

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

六大阵营（PROTOSS、TERRAN、ZERG 三大新阵营 + 加基森三帮）并列检查。PROTOSS 排在第一位检查。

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

PROTOSS 作为六大阵营之一被列入有效阵营列表（列表最后一项）。

### CardColorSwitcher.cs — 阵营颜色映射（行：162-164）

```csharp
if (tag == GAME_TAG.PROTOSS)
{
    return CardColorSwitcher.FactionColorType.TYPE_PROTOSS;
}
```

Protoss 的颜色映射。因 PROTOSS 的枚举值最大，位于 switch/if-else 嵌套的最深层（`tag > ZERG` → `else` → `tag != TERRAN` → `tag == PROTOSS`）。

### TooltipPanelManager.cs — 阵营多职业触发（行：2017）

```csharp
if (!entityBase.IsHeroPower() && (tag == GAME_TAG.PROTOSS || tag == GAME_TAG.TERRAN || tag == GAME_TAG.ZERG || tag == GAME_TAG.GRIMY_GOONS || tag == GAME_TAG.JADE_LOTUS || tag == GAME_TAG.KABAL) && entityBase.IsMultiClass() && SceneMgr.Get().GetMode() != SceneMgr.Mode.COLLECTIONMANAGER)
```

同一行中六大阵营并列检查。触发阵营多职业提示面板。

### TooltipPanelManager.cs — `SetupKeywordPanelFactionMultiClass()` PROTOSS 分支（行：2128-2135）

```csharp
if (tag == GAME_TAG.PROTOSS)
{
    headline = GameStrings.Get("GLOBAL_KEYWORD_PROTOSS_MULTI");
    description = GameStrings.Format("GLOBAL_KEYWORD_PROTOSS_MULTI_TEXT", new object[]
    {
        list.Count
    });
}
```

为 Protoss 阵营加载多职业提示面板的标题和描述文本。

### GAME_TAG.cs — 枚举定义（行：1497）

```csharp
PROTOSS = 3469,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZERG | 3457 | 并列的星海阵营 tag——Zerg（异虫） |
| TERRAN | 3458 | 并列的星海阵营 tag——Terran（人族） |
| GRIMY_GOONS | 482 | 加基森帮派阵营 tag——同一 `HasFaction()` 方法中并列 |
| KABAL | 484 | 加基森帮派阵营 tag |
| JADE_LOTUS | 483 | 加基森帮派阵营 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非 Protoss 阵营卡牌 |
| 1 | Protoss（神族）阵营卡牌——使用 Protoss 专属颜色和关键词提示 |

### dbf 记录

37 张卡牌在 CARD_TAG 中配置此 tag（46 张 Zerg vs 26 张 Terran vs 37 张 Protoss）。1 条 KEYWORD_TEXT 记录定义 Protoss 关键词文本。
