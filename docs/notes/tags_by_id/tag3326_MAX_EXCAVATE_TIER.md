# MAX_EXCAVATE_TIER (3326)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 存储 Player 实体上发掘（Excavate）机制的最高品质等级。与 `CURRENT_EXCAVATE_TIER`（3249）配合使用——前者是"当前进度"，此 tag 是"最高可达等级"。

客户端唯一消费点在 `TooltipPanelManager` 的 Excavate 关键词提示中：读取 Player 的 `MAX_EXCAVATE_TIER`，如果值等于 3（传说品质），则品质上限标签显示为"Legendary"；否则显示为"Epic"。这个判断覆盖了 `CURRENT_EXCAVATE_TIER` 的 switch 分支——一旦最大等级为 Legendary，无论当前进度是多少，都显示 Legendary 档位标签。

此 tag 位于 Player 实体上。写入方不在客户端代码中——推测由服务端在玩家获得 Excavate 卡牌时设置。

### 值的来源

值由服务端设置到 Player 实体。dbf 中无静态配置记录——纯运行时属性。

### 生命周期

推测在对局开始时由服务端根据玩家卡组设置，对局中不变化。客户端在渲染 Excavate 卡牌的关键词提示时读取。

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

`text8` 是品质上限标签——取决于 `MAX_EXCAVATE_TIER` 是否为 3。`text9` 是当前进度品质——取决于 `CURRENT_EXCAVATE_TIER` 的 switch 分支。

### GAME_TAG.cs — 枚举定义（行：173）

```csharp
MAX_EXCAVATE_TIER = 3326,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| CURRENT_EXCAVATE_TIER | 3249 | 同一代码块读取——当前发掘进度，与最高等级配合显示品质信息 |
| EXCAVATE | 3114 | 前置条件——先检查卡牌是否有 EXCAVATE tag 才读取发掘等级 |

## 值语义

**类型**：枚举（品质等级上限）

| 值 | 含义 |
|----|------|
| <3 | 最高品质为 Epic，显示"史诗"标签 |
| 3 | 最高品质为 Legendary，显示"传说"标签 |
