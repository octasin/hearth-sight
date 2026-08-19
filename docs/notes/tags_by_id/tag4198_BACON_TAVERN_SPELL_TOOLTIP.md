# BACON_TAVERN_SPELL_TOOLTIP (4198)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 2 call sites
> `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards
> 🟡 部分可见 — 仅有 enum_only 引用

## 机制

BACON_TAVERN_SPELL_TOOLTIP 是一个酒馆战棋 UI 标签，用于显示酒馆法术（Tavern Spell）的 buff 加成 tooltip。它不参与游戏逻辑——没有 HasTag/GetTag/SetTag 消费代码。

此 tag 在两个函数中被使用：

1. **GetTagsForBuffTooltip()**（行 1479）：将 tooltip tag 映射到对应的攻防 buff tag。对于 TAVERN_SPELL，映射为 `TAVERN_SPELL_ATTACK_INCREASE` 和 `TAVERN_SPELL_HEALTH_INCREASE`。

2. **SetupKeywordPanelIfNecessary()**（行 1600）：与 `BACON_ELEMENTAL_TOOLTIP` 和 `BACON_PIRATE_TOOLTIP` 共享同一处理分支。流程同 ELEMENTAL：读取玩家 buff 值，格式化为 "+X/+Y"，渲染 tooltip。

写入方未在客户端代码中——tag 值由服务端控制，tooltip 渲染时从 Player 实体读取对应的 buff 值 tag。携带此 tooltip tag 的实体类型未在客户端代码中暴露。

## 代码引用

### TooltipPanelManager.cs — GetTagsForBuffTooltip()（行：1479-1483）

```csharp
if (tagTooltip == GAME_TAG.BACON_TAVERN_SPELL_TOOLTIP)
{
    atkTag = GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE;
    healthTag = GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE;
    return;
}
```

将 tooltip tag 映射到玩家实体的酒馆法术攻/防值 tag。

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

与 ELEMENTAL 和 PIRATE 共享的分支，从玩家实体读取 buff 值并渲染 tooltip。

### GAME_TAG.cs — 枚举定义（行：1713）
```csharp
BACON_TAVERN_SPELL_TOOLTIP = 4198,
```

## 值语义

从代码推断：该 tag 本身的值不直接用于渲染——tooltip 显示的是从 Player 实体读取的酒馆法术 buff 值（`TAVERN_SPELL_ATTACK_INCREASE` / `TAVERN_SPELL_HEALTH_INCREASE`）。tag 主要用于触发 tooltip 分支匹配。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | `GLOBAL_KEYWORD_BACON_TAVERN_SPELL_BONUS` — 关键词名 "Tavern Spell Bonus" |

此 tag 不在任何卡牌的 CARD_TAG 中——纯运行时/UI tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_ELEMENTAL_TOOLTIP | 4197 | 同一 tooltip 渲染分支（buff 类 tooltip） |
| BACON_PIRATE_TOOLTIP | 4613 | 同一 tooltip 渲染分支（buff 类 tooltip） |
| TAVERN_SPELL_ATTACK_INCREASE | 3989 | GetTagsForBuffTooltip 映射的攻击力 buff tag |
| TAVERN_SPELL_HEALTH_INCREASE | 3990 | GetTagsForBuffTooltip 映射的生命值 buff tag |
