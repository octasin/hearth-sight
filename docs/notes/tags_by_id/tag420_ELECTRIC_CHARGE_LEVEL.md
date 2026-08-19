# ELECTRIC_CHARGE_LEVEL (420)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证 — GetTag 消费代码存在

## 机制

ELECTRIC_CHARGE_LEVEL 是一个数值 tag，用于冒险模式 LOE16（探险者协会）Boss 战中追踪"电荷等级"机制。该 tag 隶属于敌方英雄技能实体。

两个消费点均在 `LOE16_Boss2.cs` 中：

1. **卡牌文本更新**（行 61）：`UpdateCardText()` 方法读取该 tag 的值，根据等级选择不同的卡牌文本键名——0 为"已爆炸"、1-4 分别为不同电荷等级描述文本。

2. **视觉与语音触发**（行 114）：Boss 回合逻辑中读取该 tag，若值 ≤ 0 则激活 `SpellType.ELECTRIC_CHARGE_LEVEL_SMALL` 法术特效。

值的写入方未在客户端代码中——推测由服务端在 Boss 战特定回合或条件下更新（如电荷累积）。从代码逻辑看，该 tag 通常在 0-4 之间变化，由服务端控制递增/递减。

### 值的来源

服务端运行时写入。客户端仅读取（GetTag），未发现 SetTag 调用。

### 生命周期

对局中由服务端动态更新——Boss 战回合推进时电荷等级可能递增或重置。客户端在每次卡牌文本渲染和回合逻辑中读取最新值。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：1251）
```csharp
ELECTRIC_CHARGE_LEVEL,
```

### LOE16_Boss2.cs — `UpdateCardText()`（行：54-70）
```csharp
public override string UpdateCardText(Card card, Actor bigCardActor, string text)
{
    Player opposingSidePlayer = GameState.Get().GetOpposingSidePlayer();
    if (opposingSidePlayer.GetHeroPowerCard() != card)
    {
        return text;
    }
    int num = opposingSidePlayer.GetHeroPower().GetTag(GAME_TAG.ELECTRIC_CHARGE_LEVEL);
    if (GameState.Get().GetGameEntity().GetTag(GAME_TAG.TURN) < 2)
    {
        num = 3;
    }
    string key = "";
    switch (num)
    {
    case 0:
        key = "LOEA16_2_STAFF_TEXT_CHARGE_EXPLODED";
```
读取敌方英雄技能的电荷等级，按等级选择卡牌文本键名。前两回合固定显示等级 3 的文本。

### LOE16_Boss2.cs — Boss 回合逻辑（行：112-117）
```csharp
yield return Gameplay.Get().StartCoroutine(base.PlayBigCharacterQuoteAndWait("Elise_BigQuote.prefab:932bc9e74bb49e047ae8dd480492db26", "VO_ELISE_LOE16_ALT_1_FIRST_HALF_02.prefab:40144146aa781184cb60dc29c43d6b94", 3f, 1f, true, false));
if (GameState.Get().GetOpposingSidePlayer().GetTag(GAME_TAG.ELECTRIC_CHARGE_LEVEL) <= 0)
{
    GameState.Get().GetOpposingSidePlayer().GetHeroPowerCard().ActivateActorSpell(SpellType.ELECTRIC_CHARGE_LEVEL_SMALL);
}
```
Boss 第一回合逻辑中读取电荷等级——若 ≤ 0 则播放"电荷等级-小"法术特效。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TURN | 20 | 同代码块——前两回合强制显示等级 3 文本 |

无更多可从客户端代码确认的关联 tag。

## 值语义

**类型**：数值（枚举）

| 值 | 含义 |
|----|------|
| 0 | 电荷已爆炸（文本键 `CHARGE_EXPLODED`）——电荷耗尽状态 |
| 1 | 电荷等级 1（推测） |
| 2 | 电荷等级 2（推测） |
| 3 | 电荷等级 3（默认显示前两回合） |
| 4 | 电荷等级 4（推测——switch 未展示完整分支，但 switch 上限可达 4+） |

dbf 无记录——纯运行时 tag，值由服务端在 Boss 战逻辑中动态设置。
