# BACON_FREEZE_TOOLTIP (2455)

> **Tier 1** | `_query_tag_index.py` -> in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` -> 9 records (CARD_TAG.json + KEYWORD_TEXT.json) | `_query_card_tag.py` -> 8 cards

## 机制

BACON_FREEZE_TOOLTIP 是一个关键词提示 tag，为酒馆战棋（Battlegrounds，内部代号 BACON）中的"冻结"效果提供自定义提示文本的引用。

触发时机：在 `TooltipPanelManager` 中，当检测到随从拥有 FROZEN tag 且当前在酒馆战棋对局中时，调用 `SetupKeywordPanel(GAME_TAG.BACON_FREEZE_TOOLTIP)` 设置关键词提示面板。此 tag 作为引用传递给提示系统，指向对应的提示文本/资源。

这是一个关键词 UI 显示标记 tag：它不参与游戏逻辑，而是驱动酒馆战棋中冻结效果的工具提示显示。dbf 中有 8 条 CARD_TAG 记录和 1 条 KEYWORD_TEXT 记录，提供了实际显示的文本。

## 代码引用

### TooltipPanelManager.cs -- 关键词提示设置（行：1945-1950）
```csharp
if (GameMgr.Get() != null && GameMgr.Get().IsBattlegrounds())
{
    if (tag == GAME_TAG.FROZEN)
    {
        this.SetupKeywordPanel(GAME_TAG.BACON_FREEZE_TOOLTIP);
        return true;
    }
```
在酒馆战棋对局中，当遍历到 FROZEN tag 时，使用 BACON_FREEZE_TOOLTIP 作为引用调用 SetupKeywordPanel 建立提示面板。此模式与 BACON_STEALTH_TOOLTIP 等相邻提示 tag 一致——酒馆战棋有自己的关键词提示体系，与标准模式分离。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FROZEN | -- | 上游触发——FROZEN tag 的存在触发 BACON_FREEZE_TOOLTIP 提示的显示 |
| BACON_STEALTH_TOOLTIP | -- | 同类——酒馆战棋潜行提示 tag，在同一代码块中紧随，同为酒馆战棋专用的提示引用 tag |

## 值语义

**类型**：数值（推测为引用 ID）

此 tag 的值在客户端代码中未直接读取——它作为 `SetupKeywordPanel()` 的参数，指向提示系统的文本/资源索引。dbf 中的 8 条 CARD_TAG 记录和 1 条 KEYWORD_TEXT 记录提供了实际数据。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 8 | 酒馆战棋冻结效果相关的卡牌记录 |
| KEYWORD_TEXT | 1 | 提供 BACON_FREEZE 关键词的游戏内提示文本 |
