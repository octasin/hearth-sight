# BACON_REBORN_TOOLTIP (2870)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 58 records (CARD_TAG.json 57 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` → 57 cards
> 🟡 部分可见 — 仅有 enum_only 引用，无 HasTag/GetTag/SetTag 消费代码

## 机制

BACON_REBORN_TOOLTIP 是酒馆战棋（Battlegrounds）模式下的关键词提示 tag。当实体拥有 REBORN tag 且当前处于战棋模式时，客户端通过此 tag 在 tooltip 面板上显示"复生"关键词说明。

消费代码位于 `TooltipPanelManager` 的关键词检测逻辑中：与 `BACON_STEALTH_TOOLTIP`、`BACON_QUEST_TOOLTIP` 同一代码块，检查当前 tag 是否是 `REBORN` 且当前为战棋模式，若是则调用 `SetupKeywordPanel(GAME_TAG.BACON_REBORN_TOOLTIP)` 显示战棋版复生关键词 tooltip。这是一个纯视觉/UI tag——不参与游戏逻辑计算，仅驱动 tooltip 显示。

写入方未在客户端代码中；推测值由服务端设置。dbf 中 CARD_TAG 有 57 张战棋卡牌标记此 tag（均为 `isReferenceTag: true`），KEYWORD_TEXT 中定义了 tooltip 文本键名为 `GLOBAL_KEYWORD_BACON_REBORN`。

### 值的来源

dbf 静态配置——57 张卡牌在 CARD_TAG 中预设 `tagValue=1`（`isReferenceTag: true`），KEYWORD_TEXT 提供 tooltip 文本键名。

### 生命周期

对局开始由卡牌数据确定，对局中不变——纯显示标记。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1753）
```csharp
BACON_REBORN_TOOLTIP = 2870,
```

### TooltipPanelManager.cs — 关键词 tooltip 检测（行：1945-1967）
```csharp
if (GameMgr.Get() != null && GameMgr.Get().IsBattlegrounds())
{
    if (tag == GAME_TAG.FROZEN)
    {
        this.SetupKeywordPanel(GAME_TAG.BACON_FREEZE_TOOLTIP);
        return true;
    }
    if (tag == GAME_TAG.STEALTH)
    {
        this.SetupKeywordPanel(GAME_TAG.BACON_STEALTH_TOOLTIP);
        return true;
    }
    if (tag == GAME_TAG.QUEST)
    {
        this.SetupKeywordPanel(GAME_TAG.BACON_QUEST_TOOLTIP);
        return true;
    }
    if (tag == GAME_TAG.REBORN)
    {
        this.SetupKeywordPanel(GAME_TAG.BACON_REBORN_TOOLTIP);
        return true;
    }
}
```
在战棋模式下，当检测到 REBORN tag 时，用本 tag 作为参数调起关键词 tooltip 面板。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 57 | 均为 `tagValue=1`, `isReferenceTag: true`，57 张不同战棋卡牌（完整列表共 57 条，前 20 条见 `_query_card_tag.py 2870` 输出） |
| KEYWORD_TEXT | 1 | `m_name: GLOBAL_KEYWORD_BACON_REBORN`, `m_noteDesc: "Reborn\n"`, `m_tooltipInitOrder: 125000` |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| REBORN | 785 | 同代码块——检测到 REBORN 时调起本 tag 的 tooltip |
| BACON_STEALTH_TOOLTIP | 2704 | 同代码块相邻，战棋潜行 tooltip |
| BACON_QUEST_TOOLTIP | 2705 | 同代码块相邻，战棋任务 tooltip |
| BACON_FREEZE_TOOLTIP | 2706 | 同代码块相邻，战棋冻结 tooltip |

## 值语义

**类型**：布尔（标记）

| 值 | 含义 |
|----|------|
| 0 | 无效果 |
| 1 | 实体在战棋模式下显示复生关键词 tooltip |
