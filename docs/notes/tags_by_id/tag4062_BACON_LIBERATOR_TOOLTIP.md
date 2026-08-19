# BACON_LIBERATOR_TOOLTIP (4062)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> 🟡 部分可见（仅 enum_only 引用）| `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards

## 机制

BACON_LIBERATOR_TOOLTIP 是酒馆战棋（Battlegrounds）中载具关键词的 tooltip 渲染标记。`LIBERATOR`（解放者）是内部标识名，而 KEYWORD_TEXT 记录的 `m_noteDesc` 为 "Advanced Ballistics"（精准弹道）-- 这是对玩家显示的关键词名称。关键词名键为 `GLOBAL_KEYWORD_ADVANCED_BALLISTICS`。

在 TooltipPanelManager.SetupKeywordPanelIfNecessary 中，此 tag 与 BACON_YAMATO_CANNON_TOOLTIP、BACON_MEDIVAC_TOOLTIP 共享同一代码分支 -- 三者都是酒馆战棋载具/机械相关的关键词 tooltip。渲染时通过 `GetKeywordName(tag)` 获取关键词名、`GetKeywordTextKey(tag)` 获取描述文本键、`entityBase.GetTag(tag)` 读取 tag 值作为 tooltip 格式化参数。

## 代码引用

### TooltipPanelManager.cs -- `SetupKeywordPanelIfNecessary()`（行：1633-1649）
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

TooltipPanelManager 的 `GetKeywordName(tag)` 和 `GetKeywordTextKey(tag)` 调用按 tag ID 动态查找关键词名称和文本 -- 同组三个 tooltip 使用相同渲染逻辑但各自映射到不同的关键词字符串。BACON_YAMATO_CANNON_TOOLTIP 有额外的特殊文本替换逻辑（检查 BACON_YAMATO_CANNON 标记来切换 alt 文本），但 BACON_LIBERATOR_TOOLTIP 无此特殊处理。

### GAME_TAG.cs -- 枚举定义（行：1721）
```csharp
BACON_LIBERATOR_TOOLTIP,
```

注：此 tag 使用隐式枚举值（紧接 BACON_YAMATO_CANNON_TOOLTIP = 4061，隐式 = 4062）。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | 关键词名键 `GLOBAL_KEYWORD_ADVANCED_BALLISTICS`，文本键 `GLOBAL_KEYWORD_ADVANCED_BALLISTICS_TEXT`，tooltip 初始化顺序 93510 |
| CARD_TAG | 0 | 此 tag 不在任何卡牌的 CARD_TAG 中 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_YAMATO_CANNON_TOOLTIP | 4061 | 同一 tooltip 代码分支，共享渲染逻辑 |
| BACON_MEDIVAC_TOOLTIP | (关联) | 同一 tooltip 代码分支，共享渲染逻辑 |
| BACON_YAMATO_CANNON | 4036 | TooltipPanelManager 中检查作为 alt 文本触发条件，属同系统 |

## 值语义

**类型**：数值（推测）

从 `entityBase.GetTag(tag)` 读取 tag 值 -- 此值作为 tooltip 格式化参数传入 `string.Format(text5, tag4)`。写入方未在客户端代码中 -- 推测由服务端设置对应的 keyword 参数值。
