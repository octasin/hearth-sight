# BACON_FREE_REFRESH_COUNT (4536)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 4 条记录 (CARD_TAG.json 3 + KEYWORD_TEXT.json 1) | `_query_card_tag.py` → 3 cards
> 🟡 部分可见 — 仅有 enum_only 引用

## 机制

BACON_FREE_REFRESH_COUNT 是一个酒馆战棋 UI 标签，用于显示免费刷新次数（free refresh count）的 tooltip。它仅在实体卡牌类型为 `GAME_MODE_BUTTON` 时触发渲染。

在 `SetupKeywordPanelIfNecessary()` 中，该 tag 与 `BACON_FODDER_TOOLTIP` 共享同一处理分支。当匹配时，检查 `entityBase.GetCardType() == TAG_CARDTYPE.GAME_MODE_BUTTON` 后，通过 `GameStrings.GetKeywordName` 和 `GameStrings.GetKeywordTextKey` 获取 tooltip 文本，用 `TextUtils.TryFormat` 格式化数值后渲染。

tag 值在 dbf 中为 2、4、5（对应 3 张不同卡牌），表示免费刷新次数。

## 代码引用

### TooltipPanelManager.cs — SetupKeywordPanelIfNecessary()（行：1581-1596）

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

仅在 GAME_MODE_BUTTON 类型的实体上渲染 tooltip。格式化参数 `num` 来自之前的 GetEntityTagValuesForKeywordPanel 调用。

### GAME_TAG.cs — 枚举定义（行：2233）
```csharp
BACON_FREE_REFRESH_COUNT = 4536,
```

## 值语义

从代码推断：tag 值表示免费刷新次数，用于格式化 tooltip 文本。dbf 记录显示值范围为 2-5。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 3 | 3 张卡牌配置此 tag，值分别为 2、4、5；全部为非引用 tag |
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_REFRESH_COUNT` — 关键词名 "Refresh Count" |

3 张卡牌（cardId 77803、77804、65278）静态配置了不同的免费刷新次数。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_FODDER_TOOLTIP | 4664 | 同一 tooltip 渲染分支——共享 GAME_MODE_BUTTON 条件判断 |
