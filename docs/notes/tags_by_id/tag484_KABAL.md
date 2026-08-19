# KABAL (484)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 4 files, 5 call sites | `_classify.py` → depth: standard
> `_query_dbf_tag.py` → 5 records (CARD_TAG 4 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 4 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

暗金教（Kabal）阵营标记 tag。表示卡牌/实体属于"暗金教"阵营——加基森版本引入的三大犯罪家族之一（暗金教 Kabal / 污手党 Grimy Goons / 玉莲帮 Jade Lotus），后扩展至星际英雄传的星灵 Protoss / 人类 Terran / 异虫 Zerg。

消费场景：
- **Faction 关键词 tooltip**：在 `TooltipPanelManager` 中，如果实体是多重职业且带阵营 tag，调用 `SetupKeywordPanelFactionMultiClass()` 显示阵营特有的多重职业 tooltip（"此卡属于暗金教，可被更多职业使用"）。
- **阵营卡牌颜色渲染**：`CardColorSwitcher` 中根据阵营 tag 映射到 `FactionColorType.TYPE_KABAL`，控制卡牌边框/背景的颜色主题。
- **Faction 列表定义**：`Actor.cs` 的 `VALID_FACTIONS` 列表中将 KABAL 列为合法阵营之一，用于通用阵营逻辑（如 faction 图标显示）。
- **阵营判定**：`EntityBase.HasFaction()` 检查实体是否属于任何已知阵营——KABAL 是六个检测项之一。

4 条 CARD_TAG 记录（value 固定为 1），1 条 KEYWORD_TEXT 记录。

### 值的来源

dbf 静态配置（CARD_TAG）。卡牌定义时确定阵营归属，对局中不变化。

### 生命周期

在 tooltip 显示、卡牌颜色渲染、阵营判定时读取。值在整个生命周期中固定。

## 代码引用

### TooltipPanelManager.cs — 阵营多重职业 tooltip（行：2017-2021）
```csharp
if (!entityBase.IsHeroPower() && (tag == GAME_TAG.PROTOSS || tag == GAME_TAG.TERRAN || tag == GAME_TAG.ZERG || tag == GAME_TAG.GRIMY_GOONS || tag == GAME_TAG.JADE_LOTUS || tag == GAME_TAG.KABAL) && entityBase.IsMultiClass() && SceneMgr.Get().GetMode() != SceneMgr.Mode.COLLECTIONMANAGER)
{
	this.SetupKeywordPanelFactionMultiClass(tag, entityBase);
	return true;
}
```
KABAL 是六个阵营 tag 之一。多重职业 + 阵营 + 非编辑模式时触发阵营多重职业 tooltip。

### TooltipPanelManager.cs — 阵营 tooltip 文本（行：2107-2113）
```csharp
case GAME_TAG.KABAL:
	headline = GameStrings.Get("GLOBAL_KEYWORD_KABAL_MULTI");
	description = GameStrings.Format("GLOBAL_KEYWORD_KABAL_MULTI_TEXT", new object[]
	{
		list.Count
	});
	break;
```
KABAL 对应的 tooltip 文本 key。

### CardColorSwitcher.cs — 阵营颜色映射（行：146-147）
```csharp
case GAME_TAG.KABAL:
	return CardColorSwitcher.FactionColorType.TYPE_KABAL;
```
根据 KABAL tag 返回阵营专属颜色类型，控制卡牌边框颜色。

### Actor.cs — 合法阵营列表（行：8545-8553）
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
KABAL 是 Actor 基类定义的六个合法阵营之一，参与通用阵营逻辑（如图标渲染、阵营切换）。

### EntityBase.cs — Faction 判定（行：1060-1062）
```csharp
public bool HasFaction()
{
	return this.HasTag(GAME_TAG.PROTOSS) || this.HasTag(GAME_TAG.TERRAN) || this.HasTag(GAME_TAG.ZERG) || this.HasTag(GAME_TAG.GRIMY_GOONS) || this.HasTag(GAME_TAG.KABAL) || this.HasTag(GAME_TAG.JADE_LOTUS);
}
```
HasFaction() 遍历六个阵营 tag 判定实体是否属于任一已知阵营。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| GRIMY_GOONS | 482 | 同系列阵营 tag——污手党，共享 VALID_FACTIONS / HasFaction / 阵营 tooltip |
| JADE_LOTUS | 483 | 同系列阵营 tag——玉莲帮，共享同一逻辑 |
| PROTOSS | 3469 | 后加阵营 tag——星灵，扩展了相同的阵营体系 |
| TERRAN | 3458 | 后加阵营 tag——人类 |
| ZERG | 3457 | 后加阵营 tag——异虫 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 不属于暗金教 |
| 1 | 属于暗金教阵营——启用阵营专属卡牌颜色和多重职业 tooltip |
