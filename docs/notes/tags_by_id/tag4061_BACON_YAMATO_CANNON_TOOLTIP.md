# BACON_YAMATO_CANNON_TOOLTIP (4061)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 2 call sites
> `_query_dbf_tag.py` → 1 records (KEYWORD_TEXT) | `_query_card_tag.py` → 0 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

为酒馆战棋中"大和炮"（Yamato Cannon）战列巡洋舰武器提供关键词 tooltip 触发。此 tag 在 `TooltipPanelManager.SetupKeywordPanelIfNecessary()` 中与 `BACON_LIBERATOR_TOOLTIP` 和 `BACON_MEDIVAC_TOOLTIP` 归为一组（战列巡洋舰武器 tooltip 组）。

当实体拥有此 tag 时：
- Tooltip 面板读取 tag 值作为 tooltip 数值（如伤害量）。
- 如果实体同时拥有 `BACON_YAMATO_CANNON` (4036) 功能 tag，tooltip 使用替代文本 `GLOBAL_KEYWORD_YAMATO_CANNON_TEXT_ALT`。
- 否则使用默认关键词文本。

此 tag 在 KEYWORD_TEXT 表中有 1 条记录，定义了"大和炮"的本地化关键词名称和文本。

值的来源：KEYWORD_TEXT 表定义了此 tag 的本地化文本。功能层面，此 tag 由服务端在随从实体上设置。

### 生命周期

对局中由服务端设置。通常不变。

## 代码引用

### TooltipPanelManager.cs — `SetupKeywordPanelIfNecessary()`（行：1633-1641）

```csharp
else if (tag == GAME_TAG.BACON_YAMATO_CANNON_TOOLTIP || 
         tag == GAME_TAG.BACON_LIBERATOR_TOOLTIP || 
         tag == GAME_TAG.BACON_MEDIVAC_TOOLTIP)
{
	string keywordName4 = GameStrings.GetKeywordName(tag);
	string text5 = GameStrings.Get(GameStrings.GetKeywordTextKey(tag));
	int tag4 = entityBase.GetTag(tag);
	if (tag == GAME_TAG.BACON_YAMATO_CANNON_TOOLTIP && entityBase.HasTag(GAME_TAG.BACON_YAMATO_CANNON))
	{
		text5 = GameStrings.Get("GLOBAL_KEYWORD_YAMATO_CANNON_TEXT_ALT");
	}
```

三步：获取关键词名称 → 获取关键词默认文本 → 如果实体有大和炮功能 tag，替换为替代文本。`tag4` 为 tooltip 数值（通常为伤害值）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_YAMATO_CANNON | 4036 | 配对——此 tag 触发 tooltip 面板，4036 决定使用替代文本 |

## 值语义

**类型**：数值（tooltip 参数）

| 值 | 含义 |
|----|------|
| N | tooltip 中显示的数值参数（推测为伤害量或触发次数） |

dbf 记录：1 条 KEYWORD_TEXT 记录。功能 tag 值由服务端设置。
