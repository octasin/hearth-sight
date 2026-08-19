# TERRAN (3458)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [HasTag], 4 files, 5 call sites
> `_query_dbf_tag.py` -> 27 records (CARD_TAG.json 26 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` -> 26 cards
> Blue circle 客户端可验证

## 机制

此 tag 标记卡牌属于 Terran（人族）阵营。Terran 是炉石传说 Starcraft 联动迷你系列中的三大阵营之一（与 Zerg、Protoss 并列）。这是一个阵营/派系（faction）tag，与 ZERG（3457）功能对称。

客户端消费在四个层面，与 ZERG 共享代码路径但枚举值更大（数值在 ZERG 和 PROTOSS 之后）：

1. **实体阵营判断**（`EntityBase.HasFaction()`）：TERRAN 与 ZERG、PROTOSS 并列作为阵营检查。

2. **阵营颜色映射**（`CardColorSwitcher`）：为 Terran 分配专属颜色（`TYPE_TERRAN`）。因 TERRAN 枚举值 > ZERG，在 switch 中位于 `else if (tag == GAME_TAG.TERRAN)` 分支。

3. **关键词提示面板**（`TooltipPanelManager`）：Terran 阵营触发阵营多职业提示面板；`SetupKeywordPanelFactionMultiClass` 中为 Terran 设置专属关键词文本（`GLOBAL_KEYWORD_TERRAN_MULTI`）。TERRAN 也因枚举值 > ZERG 而位于 else 分支。

4. **有效阵营列表**（`Actor.VALID_FACTIONS`）：TERRAN 被列入有效阵营列表。

### 值的来源

值在 dbf 的 CARD_TAG 中静态配置——26 张卡牌带有此 tag。另有 KEYWORD_TEXT 记录定义 GLOBAL_KEYWORD_TERRAN 文本映射。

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

六大阵营并列检查。与 ZERG 共享此方法。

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

### CardColorSwitcher.cs — 阵营颜色映射（行：156-160）

```csharp
else
{
    if (tag == GAME_TAG.TERRAN)
    {
        return CardColorSwitcher.FactionColorType.TYPE_TERRAN;
    }
```

TERRAN 因枚举值 > ZERG 而在 else 分支中处理（而非 switch-case 内部）。返回 `TYPE_TERRAN` 颜色类型。

### TooltipPanelManager.cs — 阵营多职业触发（行：2017）

```csharp
if (!entityBase.IsHeroPower() && (tag == GAME_TAG.PROTOSS || tag == GAME_TAG.TERRAN || tag == GAME_TAG.ZERG || ...) && entityBase.IsMultiClass() && ...)
```

与 ZERG 共享的阵营关键词触发逻辑。

### TooltipPanelManager.cs — `SetupKeywordPanelFactionMultiClass()` TERRAN 分支（行：2126-2138）

```csharp
else if (tag != GAME_TAG.TERRAN)
{
    if (tag == GAME_TAG.PROTOSS)
    {
        headline = GameStrings.Get("GLOBAL_KEYWORD_PROTOSS_MULTI");
        ...
    }
}
else
{
    // TERRAN 分支——加载 GLOBAL_KEYWORD_TERRAN_MULTI 文本
```

TERRAN 在 else 分支中处理（因枚举值 > ZERG）。

### GAME_TAG.cs — 枚举定义（行：1495，隐式赋值）

```csharp
TERRAN,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ZERG | 3457 | 并列的星海阵营 tag——Zerg（异虫） |
| PROTOSS | 3469 | 并列的星海阵营 tag——Protoss（神族） |
| GRIMY_GOONS | 482 | 加基森帮派阵营 tag——同一 `HasFaction()` 方法中并列 |
| KABAL | 484 | 加基森帮派阵营 tag |
| JADE_LOTUS | 483 | 加基森帮派阵营 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 非 Terran 阵营卡牌 |
| 1 | Terran（人族）阵营卡牌——使用 Terran 专属颜色和关键词提示 |

### dbf 记录

26 张卡牌在 CARD_TAG 中配置此 tag（46 张 Zerg vs 26 张 Terran）。1 条 KEYWORD_TEXT 记录定义 Terran 关键词文本。
