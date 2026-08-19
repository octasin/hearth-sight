# BACON_YAMATO_CANNON (4036)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

标记一个随从拥有"大和炮"（Yamato Cannon）能力。在 `TooltipPanelManager.SetupKeywordPanelIfNecessary()` 中，此 tag 与 `BACON_YAMATO_CANNON_TOOLTIP` (4061) 配合使用——当实体同时拥有 tooltip tag 和此功能 tag 时，工具提示面板使用替代文本（`GLOBAL_KEYWORD_YAMATO_CANNON_TEXT_ALT`）而非默认关键词文本。

这是酒馆战棋中"战列巡洋舰"（Battlecruiser）机制的一部分：大和炮是战列巡洋舰的一种武器类型，不同 variant 拥有不同武器（大和炮、解放者、医疗运输机）。此 tag 决定大和炮变体的 tooltip 文本。

值的来源：此 tag 在客户端代码中仅被读取（HasTag），且 dbf 中无记录。写入方未在客户端代码中。

### 生命周期

推测由服务端在对局中根据随从配置设置。对局中通常不变。

## 代码引用

### TooltipPanelManager.cs — `SetupKeywordPanelIfNecessary()`（行：1638）

```csharp
if (tag == GAME_TAG.BACON_YAMATO_CANNON_TOOLTIP && entityBase.HasTag(GAME_TAG.BACON_YAMATO_CANNON))
{
	text5 = GameStrings.Get("GLOBAL_KEYWORD_YAMATO_CANNON_TEXT_ALT");
}
```

当 tooltip tag 匹配且实体拥有此功能 tag 时，使用替代文本。否则使用默认关键词文本。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_YAMATO_CANNON_TOOLTIP | 4061 | 配对——TOOLTIP 触发面板显示，此 tag 决定显示哪种文本 |

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 存在（HasTag = true） | 随从拥有大和炮武器，tooltip 使用替代文本 |
| 不存在 | 无大和炮，或使用默认 tooltip 文本 |

dbf 无静态配置记录。
