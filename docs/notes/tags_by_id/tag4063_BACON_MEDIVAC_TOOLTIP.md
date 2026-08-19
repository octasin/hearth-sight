# BACON_MEDIVAC_TOOLTIP (4063)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards
> 🟡 部分可见 — 仅有 enum_only 引用

## 机制

BACON_MEDIVAC_TOOLTIP 是一个纯视觉/UI 标签，用于在酒馆战棋（Battlegrounds）中驱动关键词提示面板（tooltip panel）的渲染。它不参与游戏逻辑——没有 HasTag/GetTag/SetTag 消费代码。

当 TooltipPanelManager 需要显示战列巡洋舰（battlecruiser）的工具提示时，会在 `SetupKeywordPanelIfNecessary()` 中检查实体 tag 是否为 `GAME_TAG.BACON_MEDIVAC_TOOLTIP`。命中后，通过 `GameStrings.GetKeywordName(tag)` 获取关键词名称，通过 `GameStrings.GetKeywordTextKey(tag)` 获取文本键，再用实体的 tag 值格式化文本后渲染 tooltip。`SetupKeywordPanelIfNecessary()` 的调用方及触发时机未在当前位置的客户端代码中暴露。

代码中 `entityBase.GetTag(tag)` 获取的是该 tooltip tag 在 entityBase 上的值，此值直接作为 `string.Format` 的参数嵌入 tooltip 文本。值的具体含义（如升级等级、数值计数）未在客户端代码中暴露。

该 tag 与 `BACON_YAMATO_CANNON_TOOLTIP` (4061) 和 `BACON_LIBERATOR_TOOLTIP` (4062) 共享同一处理分支，三者都是战列巡洋舰的 tooltip 标记。其中 YAMATO_CANNON 有额外的条件判断——当实体同时拥有 `BACON_YAMATO_CANNON` (4036) tag 时，会使用替代文本 `GLOBAL_KEYWORD_YAMATO_CANNON_TEXT_ALT`。

## 代码引用

### TooltipPanelManager.cs — SetupKeywordPanelIfNecessary()（行：1633-1648）

```csharp
else if (tag == GAME_TAG.BACON_YAMATO_CANNON_TOOLTIP || tag == GAME_TAG.BACON_LIBERATOR_TOOLTIP || tag == GAME_TAG.BACON_MEDIVAC_TOOLTIP)
{
    string keywordName4 = GameStrings.GetKeywordName(tag);
    string text5 = GameStrings.Get(GameStrings.GetKeywordTextKey(tag));
    int tag4 = entityBase.GetTag(tag);
    if (tag == GAME_TAG.BACON_YAMATO_CANNON_TOOLTIP && entityBase.HasTag(GAME_TAG.BACON_YAMATO_CANNON))
    {
        text5 = GameStrings.Get("GLOBAL_KEYWORD_YAMATO_CANNON_TEXT_ALT");
    }
    if (text5 == null)
    {
        Log.Gameplay.PrintError("TooltipPanelManager.SetupKeywordPanelIfNecessary(): Unable to load battlecruiser tooltip text.", Array.Empty<object>());
        return false;
    }
    text5 = string.Format(text5, tag4);
    this.SetupTooltipPanel(keywordName4, text5);
    return true;
}
```

### GAME_TAG.cs — 枚举定义（行：1723）
```csharp
BACON_MEDIVAC_TOOLTIP,
```

## 值语义

从代码推断：实体的 tag 值（`entityBase.GetTag(tag)` 的返回值）作为 `string.Format` 的参数直接替换 tooltip 文本中的占位符。值的含义（布尔开关 / 等级计数 / 数值参数）未在客户端代码中暴露。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_CADUCEUS_REACTOR` — 关键词名 "Caduceus Reactor" |

此 tag 不在任何卡牌的 CARD_TAG 中——它是纯运行时 tag，不通过 dbf 静态配置在卡牌上。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_YAMATO_CANNON_TOOLTIP | 4061 | 同一 tooltip 渲染分支，战列巡洋舰 tooltip 标记 |
| BACON_LIBERATOR_TOOLTIP | 4062 | 同一 tooltip 渲染分支，战列巡洋舰 tooltip 标记 |
| BACON_YAMATO_CANNON | 4036 | YAMATO_CANNON_TOOLTIP 在同一分支中检查此 tag 以切换替代文本 |
