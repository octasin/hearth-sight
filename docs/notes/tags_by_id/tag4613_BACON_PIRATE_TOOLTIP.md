# BACON_PIRATE_TOOLTIP (4613)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 2 call sites
> 🟡 部分可见（仅 enum_only 引用）| `_query_dbf_tag.py` → 1 条记录 (KEYWORD_TEXT.json) | `_query_card_tag.py` → 0 cards

## 机制

BACON_PIRATE_TOOLTIP 是一个酒馆战棋工具提示 tag，用于在卡牌悬浮时显示海盗随从的攻击力/生命值增益信息。此 tag 本身不控制任何游戏机制 -- 它仅在 `TooltipPanelManager` 中被检查，以确定当玩家鼠标悬停在具有此 tag 的卡牌上时显示什么样的工具提示。

在两个代码位置使用：(1) `GetTagsForBuffTooltip()` 中，当 tooltip 类型为 BACON_PIRATE_TOOLTIP 时，映射到攻/血增益 tag；(2) `SetupKeywordPanelIfNecessary()` 中，作为三大 tooltip 关键词之一（元素/法术/海盗），在购物阶段读取本地玩家增益数据。

此 tag 是 enum_only 引用 -- 仅在 `tag == GAME_TAG.BACON_PIRATE_TOOLTIP` 的比较中出现，无 HasTag/GetTag/SetTag 调用。核心的游戏逻辑（增益值的计算、何时更新）由服务端控制，客户端仅负责渲染工具提示。

## 代码引用

### TooltipPanelManager.cs -- `GetTagsForBuffTooltip()`（行：1491）
```csharp
if (tagTooltip == GAME_TAG.BACON_PIRATE_TOOLTIP)
{
    atkTag = GAME_TAG.BACON_PIRATE_BUFFATKVALUE;
    healthTag = GAME_TAG.BACON_PIRATE_BUFFHEALTHVALUE;
    return;
}
```
当工具提示 tag 匹配 BACON_PIRATE_TOOLTIP 时，映射到攻/血增益 tag，用于从实体读取增益值。

### TooltipPanelManager.cs -- `SetupKeywordPanelIfNecessary()`（行：1600）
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
```
在酒馆战棋购物阶段（或战斗阶段的 controller 方），若卡牌 tag 为三大工具提示关键词之一（元素、法术、海盗），调用 `GetTagsForBuffTooltip` 映射到具体增益 tag，然后从玩家实体读取增益值以设置工具提示面板。

### GAME_TAG.cs -- 枚举定义（行：1711）
```csharp
BACON_PIRATE_TOOLTIP = 4613,
```

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| KEYWORD_TEXT | 1 | 关键词文本键名：`GLOBAL_KEYWORD_BACON_PIRATE_BONUS`，m_noteDesc: "Pirate Bonus"，tooltip 初始化顺序：93003 |
| CARD_TAG | 0 | 此 tag 不在任何卡牌的 CARD_TAG 中 -- 纯运行时工具提示标记 |

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PIRATE_BUFFATKVALUE | (关联) | 工具提示中显示的攻击力增益来源 |
| BACON_PIRATE_BUFFHEALTHVALUE | (关联) | 工具提示中显示的生命值增益来源 |
| BACON_ELEMENTAL_TOOLTIP | (关联) | 同代码块中的平行判断（同类工具提示 tag） |
| BACON_TAVERN_SPELL_TOOLTIP | (关联) | 同代码块中的平行判断（同类工具提示 tag） |

## 值语义

**类型**：布尔标记（存在即生效）

客户端仅将 BACON_PIRATE_TOOLTIP 作为工具提示标识符使用 -- 比较 `tag == GAME_TAG.BACON_PIRATE_TOOLTIP` 而不是读取其值。tag 在卡牌上的存在性（是否被服务端赋予此 tag）决定了是否显示海盗增益工具提示。
