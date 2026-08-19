# BACON_ELEMENTAL_BUFFHEALTHVALUE (4001)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call site
> 🟡 部分可见（仅 enum_only 引用）| `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

BACON_ELEMENTAL_BUFFHEALTHVALUE 是一个 tooltip 渲染参数，在酒馆战棋（Battlegrounds）元素（Elemental）种族的 tooltip 显示中使用。完整的数据流分三步：

1. **映射**：`GetTagsForBuffTooltip()` 检测到 `BACON_ELEMENTAL_TOOLTIP`（4197）关键词时，将本 tag 赋值给 `healthTag` 变量（同时 `BACON_ELEMENTAL_BUFFATKVALUE` 赋值给 `atkTag`）。
2. **读取**：`SetupKeywordPanelIfNecessary()` 调用 `GetTagsForBuffTooltip` 拿到 atkTag/healthTag 后，通过 `player.GetTag(healthTag)` 从玩家实体读取本 tag 的实际数值。
3. **渲染**：将 atk 值和 health 值格式化为 `+X/+Y` 字符串，插入 keyword 文本模板，调用 `SetupTooltipPanel()` 显示。

tag 本身不驱动游戏逻辑 -- 仅作为 tooltip 数据管道中的一个参数标记。写入方未在客户端代码中，推测由服务端根据元素 buff 效果设置此 tag 的值。

## 代码引用

### TooltipPanelManager.cs -- `GetTagsForBuffTooltip()`（行：1474-1497）

映射阶段：将 tooltip 关键词映射为 atkTag / healthTag 枚举值。

```csharp
private void GetTagsForBuffTooltip(GAME_TAG tagTooltip, out GAME_TAG atkTag, out GAME_TAG healthTag)
{
    atkTag = GAME_TAG.TAG_NOT_SET;
    healthTag = GAME_TAG.TAG_NOT_SET;
    if (tagTooltip == GAME_TAG.BACON_TAVERN_SPELL_TOOLTIP)
    {
        atkTag = GAME_TAG.TAVERN_SPELL_ATTACK_INCREASE;
        healthTag = GAME_TAG.TAVERN_SPELL_HEALTH_INCREASE;
        return;
    }
    if (tagTooltip == GAME_TAG.BACON_ELEMENTAL_TOOLTIP)
    {
        atkTag = GAME_TAG.BACON_ELEMENTAL_BUFFATKVALUE;
        healthTag = GAME_TAG.BACON_ELEMENTAL_BUFFHEALTHVALUE;
        return;
    }
    if (tagTooltip == GAME_TAG.BACON_PIRATE_TOOLTIP)
    {
        atkTag = GAME_TAG.BACON_PIRATE_BUFFATKVALUE;
        healthTag = GAME_TAG.BACON_PIRATE_BUFFHEALTHVALUE;
        return;
    }
}
```

### TooltipPanelManager.cs -- `SetupKeywordPanelIfNecessary()`（行：1600-1631）

消费阶段：调用 `GetTagsForBuffTooltip` 获取 atkTag/healthTag 后，通过 `player.GetTag()` 读取实际数值，格式化为 tooltip 文本。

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

读取阶段的关键行：`player2.GetTag(enumTag)` 读取攻击力 buff 值（如 BACON_ELEMENTAL_BUFFATKVALUE），`player2.GetTag(enumTag2)` 读取生命值 buff 值（如 BACON_ELEMENTAL_BUFFHEALTHVALUE）。数据来源是玩家实体——服务端将酒馆战棋种族 buff 的累计值写入玩家身上的对应 tag，客户端 tooltip 面板按需读取并显示。

### GAME_TAG.cs -- 枚举定义（行：359）
```csharp
BACON_ELEMENTAL_BUFFHEALTHVALUE = 4001,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_ELEMENTAL_BUFFATKVALUE | 4002 | 同一 tooltip 组，分别作为 healthTag 和 atkTag 使用 |
| BACON_ELEMENTAL_TOOLTIP | 4197 | tooltip 类型标识，触发 atkTag/healthTag 赋值 |
| BACON_PIRATE_BUFFHEALTHVALUE | 4568 | 海盗种族 tooltip 中的对应 healthTag（相同 UI 模式） |
| BACON_PIRATE_BUFFATKVALUE | 4567 | 海盗种族 tooltip 中的对应 atkTag（相同 UI 模式） |
| TAVERN_SPELL_HEALTH_INCREASE | 3990 | 酒馆法术 tooltip 中的对应 healthTag（相同 UI 模式） |
| TAVERN_SPELL_ATTACK_INCREASE | 3989 | 酒馆法术 tooltip 中的对应 atkTag（相同 UI 模式） |

## 值语义

**类型**：数值（推测）

从 `SetupKeywordPanelIfNecessary()` 的消费代码可见，`GetTag(healthTag)` 读到的是整数，直接拼入 `+X/+Y` 格式。因此此 tag 的值是一个整数，表示元素获得的额外生命值数量。写入方未在客户端代码中，推测由服务端根据元素 buff 效果设置。
