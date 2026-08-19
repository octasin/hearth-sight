# SHIFTING (438)

> **数据状态**：`_query_tag_index.py` → 客户端有 GAME_TAG 枚举引用但无 HasTag/GetTag/SetTag 消费代码 | `_query_dbf_tag.py` → 1 条 KEYWORD_TEXT 记录 | `_query_card_tag.py` → 0 条记录

## 机制

此 tag 是"变形"（Shifting）关键词标记。从游戏实际表现观察，具有此关键词的随从（如"变形泽鲁斯"）会在每个回合开始时自动随机变形成另一个随从。

客户端 C# 代码显示：当此 tag 被设置时，TooltipPanelManager 会检测 `tag == GAME_TAG.SHIFTING`（以及 SHIFTING_MINION、SHIFTING_WEAPON 等子类型），读取 `TRANSFORMED_FROM_CARD` 获取变形前的卡牌 ID，然后在提示面板中展示关键词文本。不同变形来源的卡牌（102614、102564、102549）会附加额外的效果说明文本（如"获得潜行"、"获得法术伤害"、"获得剧毒"）。

值的写入和变形逻辑由服务端控制——服务端在每个回合开始时判定是否触发变形效果并写入此 tag。

## 代码引用

### TooltipPanelManager.cs — 关键词提示面板（行：1968-1990）
```csharp
if (tag == GAME_TAG.SHIFTING_MINION || tag == GAME_TAG.SHIFTING_WEAPON || 
    tag == GAME_TAG.SHIFTING_SPELL || tag == GAME_TAG.SHIFTING_TOP || 
    tag == GAME_TAG.SHIFTING)
{
    int tag8 = entityBase.GetTag(GAME_TAG.TRANSFORMED_FROM_CARD);
    if (tag8 == 0)
    {
        return false;
    }
    EntityDef entityDef = DefLoader.Get().GetEntityDef(tag8, true);
    string text10 = GameStrings.Get(GameStrings.GetKeywordTextKey(tag));
    if (tag8 == 102614)
    {
        text10 = text10 + " " + GameStrings.Get("GLOBAL_KEYWORD_SHIFTING_ADDS_STEALTH_TEXT");
    }
    if (tag8 == 102564)
    {
        text10 = text10 + " " + GameStrings.Get("GLOBAL_KEYWORD_SHIFTING_ADDS_SPELL_DAMAGE_TEXT");
    }
    if (tag8 == 102549)
    {
        text10 = text10 + " " + GameStrings.Get("GLOBAL_KEYWORD_SHIFTING_ADDS_POISONOUS_TEXT");
    }
    this.SetupTooltipPanel(entityDef.GetName(), text10);
    return true;
}
```
客户端在渲染关键词提示面板时检测 SHIFTING 系列 tag。根据 `TRANSFORMED_FROM_CARD` 获取变形前的原始卡牌，从 GameStrings 中读取关键词文本，针对特定变形来源附加额外效果说明（潜行/法术伤害/剧毒）。`SHIFTING` 本身是一个通用标记，`SHIFTING_MINION`/`SHIFTING_WEAPON` 等是具体类型。

### TooltipPanelManager.cs — 关键词入口（行：1702）
```csharp
if (num != 0 && tag == GAME_TAG.SHIFTING)
{
    int entityId2 = entityBase.GetEntityId();
    Entity entity3 = GameState.Get().GetEntity(entityId2);
```
另一个入口点在检测到 SHIFTING tag 被设置时获取实体对象，用于后续的关键词面板渲染。

### GAME_TAG.cs — 枚举定义（行：635-639）
```csharp
SHIFTING = 438,
SHIFTING_MINION = 549,
SHIFTING_WEAPON,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SHIFTING_MINION | 549 | SHIFTING 的子类型——随从变形 |
| SHIFTING_WEAPON | 550（推测） | SHIFTING 的子类型——武器变形 |
| TRANSFORMED_FROM_CARD | 待确认 | 记录变形前的原始卡牌 ID，与 SHIFTING 协同使用 |

## 值语义

**类型**：推测为布尔

| 值 | 含义 |
|----|------|
| 1 | 该卡牌具有变形关键词 |
| 0 | 无变形效果 |
