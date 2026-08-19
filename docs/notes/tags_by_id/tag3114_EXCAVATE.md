# EXCAVATE (3114)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` → 29 records (CARD_TAG 28 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 28 cards
> 🟡 部分可见 — 仅 enum_only 引用

## 机制

EXCAVATE 是一个关键词标记 tag，在游戏中用于"发掘"(Excavate) 机制。客户端代码仅在 TooltipPanelManager 的关键词提示渲染中使用，通过 `GAME_TAG.EXCAVATE` 枚举引用来查找并渲染发掘相关的 tooltip。

从代码可见，发掘推测是一个玩家级别的关键词系统（代码中通过 `player3.GetTag` 读取关联 tag），依赖服务端维护的三个关联 tag：`MAX_EXCAVATE_TIER`（最高发掘等级）、`CURRENT_EXCAVATE_TIER`（当前发掘等级）。TooltipPanelManager 根据玩家当前的发掘等级显示对应稀有度的文本（Common/Rare/Epic/Legendary），并根据是否达到最高等级来格式化描述文本。

此 tag 本身在工具箱提示渲染外无其他客户端消费代码（无 HasTag/GetTag/SetTag），其值可能由服务端写入。

## 代码引用

### TooltipPanelManager.cs — `SetupKeywordPanelIfNecessary()`（行：1778-1807）

```csharp
if (num != 0 && tag == GAME_TAG.EXCAVATE && mode == SceneMgr.Mode.GAMEPLAY)
{
    int controllerId3 = entityBase.GetControllerId();
    Player player3 = GameState.Get().GetPlayer(controllerId3);
    string text8 = (player3.GetTag(GAME_TAG.MAX_EXCAVATE_TIER) == 3) 
        ? GameStrings.Get("GLOBAL_KEYWORD_EXCAVATE_LEGENDARY") 
        : GameStrings.Get("GLOBAL_KEYWORD_EXCAVATE_EPIC");
    int tag5 = player3.GetTag(GAME_TAG.CURRENT_EXCAVATE_TIER);
    string text9 = "";
    switch (tag5)
    {
    case 0:
        text9 = GameStrings.Get("GLOBAL_KEYWORD_EXCAVATE_COMMON");
        break;
    case 1:
        text9 = GameStrings.Get("GLOBAL_KEYWORD_EXCAVATE_RARE");
        break;
    case 2:
        text9 = GameStrings.Get("GLOBAL_KEYWORD_EXCAVATE_EPIC");
        break;
    case 3:
        text9 = GameStrings.Get("GLOBAL_KEYWORD_EXCAVATE_LEGENDARY");
        break;
    }
    string keywordName5 = GameStrings.GetKeywordName(tag);
    string description4 = GameStrings.Format("GLOBAL_KEYWORD_EXCAVATE_GAMEPLAY", new object[]
    {
        text8,
        text9
    });
    this.SetupTooltipPanel(keywordName5, description4);
    return true;
}
```

这是 enum_only 引用——TooltipPanelManager 在遍历实体 tag 时，通过 `tag == GAME_TAG.EXCAVATE` 匹配到本 tag，然后读取玩家级别的 `MAX_EXCAVATE_TIER` 和 `CURRENT_EXCAVATE_TIER` 来构造 tooltip 文本。本 tag 本身不被读取为数值，仅作为关键词识别标记。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| MAX_EXCAVATE_TIER | 3326 | 发掘最高等级，决定描述文本中展示"传说"还是"史诗" |
| CURRENT_EXCAVATE_TIER | 3249 | 当前发掘等级（0-3），对应 Common/Rare/Epic/Legendary 文本 |
| HERALD | 4309 | TooltipPanelManager 中 EXCAVATE 之后的相邻关键词分支（行 1809） |

## 值语义

**类型**：推测为布尔（存在标记）

| 值 | 含义 |
|----|------|
| 1 | 该卡牌具有发掘关键词（CARD_TAG 中所有 28 条记录均为 1） |

写入方未在客户端代码中。从名称和 CARD_TAG 数据推断，值为 1 表示卡牌拥有发掘能力。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 28 | 全部 value=1，其中 11 条 isReferenceTag=1 |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_EXCAVATE`，`m_tooltipInitOrder=137000` |
