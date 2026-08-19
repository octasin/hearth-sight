# BACON_FODDER_TOOLTIP (4664)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> 🟡 部分可见（仅 enum_only 引用）| `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards

## 机制

BACON_FODDER_TOOLTIP 是一个酒馆战棋工具提示 tag，用于在游戏模式按钮（`GAME_MODE_BUTTON` card type）上显示饲料随从数量的工具提示。当 `tag == GAME_TAG.BACON_FODDER_TOOLTIP` 且实体卡牌类型为 `GAME_MODE_BUTTON` 时，TooltipPanelManager 通过 `GameStrings.GetKeywordName(tag)` 和 `GameStrings.GetKeywordTextKey(tag)` 获取关键词名称和文本键，使用 `TextUtils.TryFormat` 格式化后显示工具提示。

此 tag 的检测与 BACON_FREE_REFRESH_COUNT 共用同一代码路径。

**枚举重名**：此 tag ID 4664 在 GAME_TAG.cs 中有两个枚举名 -- `BACON_FODDER_TOOLTIP`（行 1715）和 `BACON_FODDERS_IN_REFRESH`（行 2247）。代码中实际使用的是 `BACON_FODDER_TOOLTIP`。

## 代码引用

### TooltipPanelManager.cs -- `SetupKeywordPanelIfNecessary()`（行：1581-1598）
```csharp
if (tag == GAME_TAG.BACON_FREE_REFRESH_COUNT || tag == GAME_TAG.BACON_FODDER_TOOLTIP)
{
    if (entityBase.GetCardType() == TAG_CARDTYPE.GAME_MODE_BUTTON)
    {
        string keywordName2 = GameStrings.GetKeywordName(tag);
        string text3 = GameStrings.Get(GameStrings.GetKeywordTextKey(tag));
        if (text3 == null)
        {
            Log.Gameplay.PrintError("TooltipPanelManager.SetupKeywordPanelIfNecessary(): Unable to load free refresh count text.", Array.Empty<object>());
            return false;
        }
        text3 = TextUtils.TryFormat(text3, new object[]
        {
            num
        });
        this.SetupTooltipPanel(keywordName2, text3);
    }
    return true;
}
```
当 tag 为 BACON_FODDER_TOOLTIP（或 BACON_FREE_REFRESH_COUNT）且卡牌类型为 GAME_MODE_BUTTON 时，加载关键词文本并通过 `SetupTooltipPanel` 显示工具提示。文本中包含一个格式化参数 `num`。

### GAME_TAG.cs -- 枚举定义（行：1715）
```csharp
BACON_FODDER_TOOLTIP = 4664,
```
注：同一 ID 在行 2247 另有 `BACON_FODDERS_IN_REFRESH = 4664`。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | 关键词文本键名：`GLOBAL_KEYWORD_BACON_FODDER_COUNT`，m_noteDesc: "Fodders in Refresh"，tooltip 初始化顺序：94004 |
| CARD_TAG | 0 | 此 tag 不在任何卡牌的 CARD_TAG 中 -- 纯运行时工具提示标记 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_FREE_REFRESH_COUNT | (关联) | 同代码路径的平行判断 |
| BACON_FODDER | 3668 | 命名相关（FODDER 系列） |

## 值语义

**类型**：布尔标记（存在即生效）

客户端代码仅比较 `tag == GAME_TAG.BACON_FODDER_TOOLTIP`，不读取其值。tag 的存在性决定是否在 GAME_MODE_BUTTON 上显示饲料计数工具提示。
