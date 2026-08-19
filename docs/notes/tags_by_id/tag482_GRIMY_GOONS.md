# GRIMY_GOONS (482)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 4 files, 5 call sites
> `_query_dbf_tag.py` → 6 records (CARD_TAG + KEYWORD_TEXT) | `_query_card_tag.py` → 5 cards
> 🔵 客户端可验证

## 机制

GRIMY_GOONS 是炉石传说六大阵营 tag 之一（暗金教 / 污手党 / 玉莲帮 / 异虫 / 人族 / 星灵），标记卡牌属于"污手党"阵营。客户端从以下 4 个维度消费此 tag：

1. **阵营检测 (EntityBase.HasFaction)**：判断实体是否属于任何阵营（与 PROTOSS / TERRAN / ZERG / KABAL / JADE_LOTUS 并列 OR 检查）。
2. **视觉水印 (Actor.VALID_FACTIONS)**：有效阵营列表，用于在卡牌美术上渲染阵营水印标记。
3. **颜色主题 (CardColorSwitcher)**：switch case 将 GRIMY_GOONS 映射到 TYPE_GRIMY_GOONS 颜色方案，用于多职业阵营卡牌的 UI 着色。
4. **关键词提示 (TooltipPanelManager)**：多职业阵营卡牌的关键词提示面板渲染——命中时调用 `SetupKeywordPanelFactionMultiClass`，显示阵营专属关键词文本。

dbf 有 5 条 CARD_TAG 记录（全部值为 1）和 1 条 KEYWORD_TEXT 记录（文本键 `GLOBAL_KEYWORD_GRIMY_GOONS`）。

### 值的来源

dbf 静态配置。5 张卡牌在 CARD_TAG 中持有 `GRIMY_GOONS = 1`。写入方未在客户端代码中。

### 生命周期

客户端仅读取（HasTag + switch case），无 SetTag 调用。推测 tag 值由 dbf 在卡牌定义时设定，对局中不会动态变化，但服务端行为客户端不可得。

## 代码引用

### Actor.cs — VALID_FACTIONS 列表（行：8547）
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
六大阵营 tag 列表。Actor 使用此列表判断是否应在卡牌上绘制阵营视觉水印。

### CardColorSwitcher.cs — `GetFactionColorTypeForTag()`（行：142）
```csharp
switch (tag)
{
case GAME_TAG.GRIMY_GOONS:
    return CardColorSwitcher.FactionColorType.TYPE_GRIMY_GOONS;
case GAME_TAG.JADE_LOTUS:
    return CardColorSwitcher.FactionColorType.TYPE_JADE_LOTUS;
case GAME_TAG.KABAL:
    return CardColorSwitcher.FactionColorType.TYPE_KABAL;
// ... ZERG etc.
}
```
将阵营 tag 映射到对应的颜色方案类型，用于多职业阵营卡牌的 UI 着色。

### EntityBase.cs — `HasFaction()`（行：1062）
```csharp
public bool HasFaction()
{
    return this.HasTag(GAME_TAG.PROTOSS) || this.HasTag(GAME_TAG.TERRAN) || this.HasTag(GAME_TAG.ZERG) || this.HasTag(GAME_TAG.GRIMY_GOONS) || this.HasTag(GAME_TAG.KABAL) || this.HasTag(GAME_TAG.JADE_LOTUS);
}
```
判断实体是否属于任何阵营。六大阵营 tag 并列 OR 检查。

### TooltipPanelManager.cs — 多职业阵营关键词（行：2017）
```csharp
if (!entityBase.IsHeroPower() && (tag == GAME_TAG.PROTOSS || tag == GAME_TAG.TERRAN || tag == GAME_TAG.ZERG || tag == GAME_TAG.GRIMY_GOONS || tag == GAME_TAG.JADE_LOTUS || tag == GAME_TAG.KABAL) && entityBase.IsMultiClass() && SceneMgr.Get().GetMode() != SceneMgr.Mode.COLLECTIONMANAGER)
{
    this.SetupKeywordPanelFactionMultiClass(tag, entityBase);
    return true;
}
```
当实体为多职业且持有阵营 tag 时，使用专属的多职业阵营关键词面板。

### TooltipPanelManager.cs — `SetupKeywordPanelFactionMultiClass()`（行：2093）
```csharp
case GAME_TAG.GRIMY_GOONS:
    headline = GameStrings.Get("GLOBAL_KEYWORD_GRIMY_GOONS_MULTI");
    description = GameStrings.Format("GLOBAL_KEYWORD_GRIMY_GOONS_MULTI_TEXT", new object[] { list.Count });
    break;
```
显示阵营专属的关键词提示文本，包含多职业数量信息。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 5 | 全部值为 1，无 isReferenceTag |
| KEYWORD_TEXT | 1 | 文本键：`GLOBAL_KEYWORD_GRIMY_GOONS`；noteDesc: "Grimy Goons"。多职业变体文本键 `GLOBAL_KEYWORD_GRIMY_GOONS_MULTI` 在 TooltipPanelManager 代码中也使用 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| KABAL | 483 | 同一阵营系统——六大阵营 OR 检查、同一 switch case、同一 VALID_FACTIONS 列表 |
| JADE_LOTUS | 484 | 同上，六大阵营之一 |
| PROTOSS | 4453 | 同上，星灵阵营 |
| TERRAN | 4454 | 同上，人族阵营 |
| ZERG | 4455 | 同上，异虫阵营 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 / 未设置 | 不属于污手党阵营 |
| 1 | 属于污手党阵营——触发阵营水印、颜色主题、关键词提示 |
