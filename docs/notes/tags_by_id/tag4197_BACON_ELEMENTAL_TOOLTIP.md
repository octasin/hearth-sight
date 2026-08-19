# BACON_ELEMENTAL_TOOLTIP (4197)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 2 call sites
> `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards
> 🟡 部分可见 — 仅有 enum_only 引用

## 机制

BACON_ELEMENTAL_TOOLTIP 是一个酒馆战棋 UI 标签，用于显示元素种族（Elemental）的 buff 加成 tooltip。它不参与游戏逻辑——没有 HasTag/GetTag/SetTag 消费代码。

此 tag 在两个函数中被使用：

1. **GetTagsForBuffTooltip()**（行 1485）：将 tooltip tag 映射到对应的攻防 buff tag。对于 ELEMENTAL，映射为 `BACON_ELEMENTAL_BUFFATKVALUE` 和 `BACON_ELEMENTAL_BUFFHEALTHVALUE`。

2. **SetupKeywordPanelIfNecessary()**（行 1600）：与 `BACON_TAVERN_SPELL_TOOLTIP` 和 `BACON_PIRATE_TOOLTIP` 共享同一处理分支。流程是：获取当前玩家控制的 buff 值（`player2.GetTag(enumTag)` 和 `player2.GetTag(enumTag2)`），格式化为 "+X/+Y" 字符串，通过 `GameStrings.GetKeywordName`/`GetKeywordTextKey` 获取关键词名称和文本后渲染 tooltip。在酒馆战棋购物阶段使用本地玩家，否则使用实体控制者。

写入方未在客户端代码中——tag 值由服务端控制，tooltip 渲染时从 Player 实体读取对应的 buff 值 tag。携带此 tooltip tag 的实体类型未在客户端代码中暴露。

## 代码引用

### TooltipPanelManager.cs — GetTagsForBuffTooltip()（行：1485-1490）

```csharp
if (tagTooltip == GAME_TAG.BACON_ELEMENTAL_TOOLTIP)
{
    atkTag = GAME_TAG.BACON_ELEMENTAL_BUFFATKVALUE;
    healthTag = GAME_TAG.BACON_ELEMENTAL_BUFFHEALTHVALUE;
    return;
}
```

将 tooltip tag 映射到玩家实体的攻/防值 tag，供后续读取 buff 数值。

### TooltipPanelManager.cs — SetupKeywordPanelIfNecessary()（行：1600-1631）

```csharp
if (tag == GAME_TAG.BACON_ELEMENTAL_TOOLTIP || tag == GAME_TAG.BACON_TAVERN_SPELL_TOOLTIP || tag == GAME_TAG.BACON_PIRATE_TOOLTIP)
{
    Player player2;
    if (ZoneMgr.Get().IsBattlegroundShoppingPhase())
    {
        player2 = GameState.Get().GetLocalSidePlayer();
    }
    else
    {
        int controllerId2 = entityBase.GetControllerId();
        player2 = GameState.Get().GetPlayer(controllerId2);
        if (player2 == null)
        {
            player2 = GameState.Get().GetLocalSidePlayer();
        }
    }
    GAME_TAG enumTag;
    GAME_TAG enumTag2;
    this.GetTagsForBuffTooltip(tag, out enumTag, out enumTag2);
    int tag2 = player2.GetTag(enumTag);
    int tag3 = player2.GetTag(enumTag2);
    string keywordName3 = GameStrings.GetKeywordName(tag);
    string text4 = GameStrings.Get(GameStrings.GetKeywordTextKey(tag));
    string arg2 = "+" + tag2.ToString() + "/+" + tag3.ToString();
    if (text4 == null)
    {
        Log.Gameplay.PrintError("TooltipPanelManager.SetupKeywordPanelIfNecessary(): Unable to load Elemental bonus text.", Array.Empty<object>());
        return false;
    }
    text4 = string.Format(text4, arg2);
    this.SetupTooltipPanel(keywordName3, text4);
    return true;
}
```

从玩家实体读取 buff 值，格式化为 "+X/+Y" 显示在 tooltip 中。

### GAME_TAG.cs — 枚举定义（行：1709）
```csharp
BACON_ELEMENTAL_TOOLTIP = 4197,
```

## 值语义

从代码推断：该 tag 在实体上的值本身不直接使用——tooltip 显示的是通过 `GetTagsForBuffTooltip()` 映射后从 Player 实体读取的 buff 值（`BACON_ELEMENTAL_BUFFATKVALUE` / `BACON_ELEMENTAL_BUFFHEALTHVALUE`）。tag 的存在主要用于触发 tooltip 分支匹配。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_BACON_ELEMENTAL_BONUS` — 关键词名 "Elemental Bonus" |

此 tag 不在任何卡牌的 CARD_TAG 中——纯运行时/UI tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_TAVERN_SPELL_TOOLTIP | 4198 | 同一 tooltip 渲染分支（buff 类 tooltip） |
| BACON_PIRATE_TOOLTIP | 4613 | 同一 tooltip 渲染分支（buff 类 tooltip） |
| BACON_ELEMENTAL_BUFFATKVALUE | 4002 | GetTagsForBuffTooltip 映射的攻击力 buff tag |
| BACON_ELEMENTAL_BUFFHEALTHVALUE | 4001 | GetTagsForBuffTooltip 映射的生命值 buff tag |
