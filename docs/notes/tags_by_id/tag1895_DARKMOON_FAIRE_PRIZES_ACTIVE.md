# DARKMOON_FAIRE_PRIZES_ACTIVE (1895)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [GetTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

标记酒馆战棋对局中暗月马戏团奖品（Darkmoon Faire Prizes）机制是否激活。这是一个游戏实体（game entity）级别的 tag——值绑定在对局的 game entity 上而非玩家或卡牌上，控制全局 UI 行为。

客户端有两处消费，均在酒馆战棋相关代码中：
1. **卡组上限按钮可见性**：`BaconDeckCapToggle` 在 `UpdateVisibility()` 中读取此 tag——当暗月奖品激活时隐藏卡组上限 UI 对象（因为暗月奖品机制会临时提升手牌上限）。
2. **商店 tooltip 文案切换**：`TB_BaconShop` 在显示卡组槽位 tooltip 时检查此 tag——若激活，第 1 号槽位（index == 1）的 tooltip 从标准描述切换为暗月奖品专属文案。

### 值的来源

dbf 无记录——运行时游戏状态 tag。由服务端根据对局规则设置——在暗月马戏团奖品回合开始时设为 1，结束时清 0。写入方未在客户端代码中。

### 生命周期

对局中特定回合（暗月奖品回合）由服务端控制开启和关闭。客户端在 UI 刷新时读取。

## 代码引用

### BaconDeckCapToggle.cs — `UpdateVisibility()`（行：29-36）

```csharp
private void UpdateVisibility()
{
    bool flag = GameState.Get().GetGameEntity().GetTag(GAME_TAG.DARKMOON_FAIRE_PRIZES_ACTIVE) == 1;
    GameObject[] array = this.deckCapObjects;
    for (int i = 0; i < array.Length; i++)
    {
        array[i].SetActive(!flag);
    }
}
```

当暗月奖品激活时，将卡组上限相关的所有 UI 对象设为不可见（`SetActive(false)`）。暗月奖品回合中玩家手牌上限临时提升，显示卡组上限数字会误导玩家。

### TB_BaconShop.cs — 卡组 tooltip 文案（行：351-359）

```csharp
bool flag = GameState.Get().GetGameEntity().GetTag(GAME_TAG.DARKMOON_FAIRE_PRIZES_ACTIVE) == 1;
if (index == 1 && flag)
{
    int count = GameState.Get().GetFriendlySidePlayer().GetDeckZone().GetCards().Count;
    int num2 = 4 - count;
    headline = GameStrings.Get("GAMEPLAY_TOOLTIP_BACON_DARKMOON_PRIZES_HEADLINE");
    description = GameStrings.Format("GAMEPLAY_TOOLTIP_BACON_DARKMOON_PRIZES_DESC", ...);
```

当鼠标悬停在卡组第 1 号槽位且暗月奖品激活时，tooltip 显示暗月奖品专属的标题和描述文本——告知玩家当前可获得的暗月奖品数量（基于卡组剩余空间计算）。

### GAME_TAG.cs — 枚举定义（行：67）

```csharp
DARKMOON_FAIRE_PRIZES_ACTIVE = 1895,
```

## 关联 tag

无直接代码关联的 tag。此 tag 作为独立的游戏状态标记使用，不与其他 tag 交互。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 暗月奖品未激活——标准酒馆战棋 UI：卡组上限按钮可见，标准 tooltip |
| 1 | 暗月奖品激活——隐藏卡组上限按钮，tooltip 切换为暗月奖品文案 |
