# BACON_BLOODGEMBUFFATKVALUE (1844)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

存储酒馆战棋（Battlegrounds）中血宝石（Blood Gem）对随从的攻击力加成值。这是一个玩家级别的 tag——值绑定在玩家实体上而非随从实体上，表示该玩家的血宝石当前提供多少点攻击力加成。

客户端在 TooltipPanelManager 的关键词提示面板中使用此 tag：当显示血宝石关键词的 tooltip 时，读取当前玩家和对手玩家的此 tag 值，动态生成 "+X/+Y" 格式的血宝石加成文本。敌我双方的加成值可能不同（取决于各自的 buff 叠层），tooltip 会同时展示双方数值。

### 值的来源

dbf 无记录——运行时玩家状态 tag。写入方未在客户端代码中，由服务端根据酒馆战棋中血宝石 buff 的累积效果维护。

### 生命周期

对局中随血宝石 buff 叠层变化由服务端更新。客户端在 tooltip 展示时读取。

## 代码引用

### TooltipPanelManager.cs — 血宝石关键词 tooltip 主体（行：1549-1559）

```csharp
int num5 = player.GetTag(GAME_TAG.BACON_BLOODGEMBUFFATKVALUE) + 1;
int num6 = player.GetTag(GAME_TAG.BACON_BLOODGEMBUFFHEALTHVALUE) + 1;
string keywordName = GameStrings.GetKeywordName(tag);
string text = GameStrings.Get(GameStrings.GetKeywordTextKey(tag));
string arg = "+" + num5.ToString() + "/+" + num6.ToString();
if (text == null)
{
    Log.Gameplay.PrintError("TooltipPanelManager.SetupKeywordPanelIfNecessary(): Unable to load Blood Gem text.", Array.Empty<object>());
    return false;
}
text = string.Format(text, arg);
```

读取当前玩家（触发 tooltip 的卡牌所属玩家）的血宝石 ATK 和生命值加成值，格式化为 "+X/+Y" 后填充到血宝石关键词文本中。tag 值 +1 的规则从代码逻辑推断：血宝石基础加成固定为 +1/+1，tag 中存储的是额外叠层数。

### TooltipPanelManager.cs — 对手加成对比显示（行：1560-1573）

```csharp
if (player.GetEntityId() != GameState.Get().GetLocalSidePlayer().GetEntityId())
{
    Player localSidePlayer = GameState.Get().GetLocalSidePlayer();
    int num7 = localSidePlayer.GetTag(GAME_TAG.BACON_BLOODGEMBUFFATKVALUE) + 1;
    int num8 = localSidePlayer.GetTag(GAME_TAG.BACON_BLOODGEMBUFFHEALTHVALUE) + 1;
    if (num5 != 1 || num6 != 1 || num7 != 1 || num8 != 1)
    {
        string text2 = GameStrings.Get("GLOBAL_KEYWORD_BLOOD_GEM_TEXT_ADDITIONAL");
        if (text2 != null)
        {
            arg = "+" + num7.ToString() + "/+" + num8.ToString();
            text2 = string.Format(text2, arg);
            text += text2;
        }
    }
```

如果触发 tooltip 的卡牌属于对手玩家（非本地玩家），额外读取本地玩家的血宝石加成值，追加显示一条对比文本——当双方至少有一方的血宝石加成不为默认值 1 时才显示。

### GAME_TAG.cs — 枚举定义（行：~2100 附近）

```csharp
BACON_BLOODGEMBUFFATKVALUE = 1844,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_BLOODGEMBUFFHEALTHVALUE | 2827 | 并列：同代码块中使用，血宝石的生命值加成，与 ATK 值一起组成 "+X/+Y" 文案 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 血宝石无额外 ATK 加成——基础值 +1 ATK |
| N（N > 0） | 血宝石额外提供 N+1 ATK（基础 +1 + 额外 N） |
