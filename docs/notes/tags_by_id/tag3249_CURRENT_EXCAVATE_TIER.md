# CURRENT_EXCAVATE_TIER (3249)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 存储 Player 实体上当前**发掘（Excavate）**的等级。Excavate 是炉石的一个关键字机制——每次发掘（使用带 Excavate 的卡牌）会推进发掘进度，不同等级对应不同的宝藏品质。

客户端唯一消费点在 `TooltipPanelManager` 的 Excavate 关键词提示逻辑中：读取 Player 实体的 `CURRENT_EXCAVATE_TIER` 值，根据值（0-3+）显示对应品质的发掘进度文字——Common (0)、Rare (1)、Epic (2)、Legendary (3)。当玩家已达到最高发掘等级（`MAX_EXCAVATE_TIER == 3`）时，不管当前 tier 是什么，都显示 Legendary 品质。

此 tag 位于 Player 实体上，是对局中动态变化的进度计数器。写入方（发掘触发时如何递增 tier）未在客户端代码中暴露——推测由服务端控制。

### 值的来源

值由服务端在对局中根据发掘次数写入 Player 实体。dbf 中无静态配置记录——纯运行时计数器。

### 生命周期

对局中每次使用 Excavate 卡牌后值递增。客户端在渲染 Excavate 卡牌的关键词提示时读取。写入方未在客户端代码中。

## 代码引用

### TooltipPanelManager.cs — Excavate 关键词提示（行：1777-1798）

```csharp
if (num != 0 && tag == GAME_TAG.EXCAVATE && mode == SceneMgr.Mode.GAMEPLAY)
{
    int controllerId3 = entityBase.GetControllerId();
    Player player3 = GameState.Get().GetPlayer(controllerId3);
    string text8 = (player3.GetTag(GAME_TAG.MAX_EXCAVATE_TIER) == 3) ? GameStrings.Get("GLOBAL_KEYWORD_EXCAVATE_LEGENDARY") : GameStrings.Get("GLOBAL_KEYWORD_EXCAVATE_EPIC");
    int tag5 = player3.GetTag(GAME_TAG.CURRENT_EXCAVATE_TIER);
    string text9 = "";
    switch (tag5)
    {
    case 0:
        text9 = GameStrings.Get("GLOBAL_KEYWORD_EXCAVATE_COMMON");
        break;
    case 1:
        text9 = GameStrings.Get("GLOBAL_KEYWORD_EXCAVATE_RARE");
        break;
    case 2:
        text9 = GameStrings.Get("GLOBAL_KEYWORD_EXCAVATE_EPIC");
        break;
    case 3:
```

读取 Player 的 `CURRENT_EXCAVATE_TIER`，通过 switch 分支将数值映射为品质文字字符串。同时检查 `MAX_EXCAVATE_TIER` 决定当前上限的品质标签。

### GAME_TAG.cs — 枚举定义（行：171）

```csharp
CURRENT_EXCAVATE_TIER = 3249,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| EXCAVATE | 3114 | 消费此 tag 的前置条件——先检查卡牌是否有 EXCAVATE tag 才读取当前等级 |
| MAX_EXCAVATE_TIER | 3326 | 同代码块读取——发掘机制的最高等级，影响品质上限标签 |

## 值语义

**类型**：枚举（发掘等级）

| 值 | 含义 |
|----|------|
| 0 | Common（普通）品质 |
| 1 | Rare（稀有）品质 |
| 2 | Epic（史诗）品质 |
| 3+ | Legendary（传说）品质——当 MAX_EXCAVATE_TIER=3 时显示，否则显示 Epic |
