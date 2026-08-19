# RESOURCES (26)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 4 files, 7 call sites, depth: standard
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

RESOURCES 是 Player 实体上的数值 tag，表示当前可用的**总**法力水晶数量（包括空水晶和已使用的水晶）。这个值在回合推进时由服务端递增（每回合 +1），是"法力水晶上限"而非"剩余法力值"。

客户端读取 RESOURCES 的主要场景是 UI 显示——ManaCounter 用它更新水晶计数器上的数字（如 "3/5" 中的 5）。实际可用法力计算由 `Player.GetNumAvailableResources()` 完成，公式为：`RESOURCES + TEMP_RESOURCES - RESOURCES_USED - queuedSpentMana - usedTempMana`。

### 值的来源

服务端在回合开始时通过 tag change 写入。客户端在 `InitManaCrystalMgr()` 中一次性读取所有法力相关 tag 来初始化水晶管理器。

### 生命周期

- **写入**：服务端在回合 resource 阶段写入新值
- **读取**：ManaCounter 和 BaconTrinketBacker（酒馆战棋饰品）显示当前水晶总数；BaconShopTutorial 在进入商店阶段时读取；对手 Player 变化时也读取（`OnOpposingPlayerTagChanged`）
- **变化**：每个回合递增（通常从 0 或 1 开始），对局中会变化
- **持久性**：整个对局持续

## 代码引用

### Player.cs — `GetNumAvailableResources()`（行：405-416）

```csharp
public int GetNumAvailableResources()
{
    int tag = base.GetTag(GAME_TAG.TEMP_RESOURCES);
    int tag2 = base.GetTag(GAME_TAG.RESOURCES);
    int tag3 = base.GetTag(GAME_TAG.RESOURCES_USED);
    int num = tag2 + tag - tag3 - this.m_queuedSpentMana - this.m_usedTempMana;
    if (num >= 0)
    {
        return num;
    }
    return 0;
}
```

实际可用法力水晶的计算：总水晶（RESOURCES + TEMP_RESOURCES）减去已消耗（RESOURCES_USED + 队列中的预花费 + 已用临时法力）。RESOURCES 是计算的基础值。

### Player.cs — `InitManaCrystalMgr()`（行：2086-2103）

```csharp
private void InitManaCrystalMgr()
{
    if (!this.IsFriendlySide())
    {
        return;
    }
    int tag = base.GetTag(GAME_TAG.TEMP_RESOURCES);
    int tag2 = base.GetTag(GAME_TAG.RESOURCES);
    int tag3 = base.GetTag(GAME_TAG.RESOURCES_USED);
    int tag4 = base.GetTag(GAME_TAG.OVERLOAD_OWED);
    int tag5 = base.GetTag(GAME_TAG.OVERLOAD_LOCKED);
    ManaCrystalMgr.Get().AddManaCrystals(tag2, false);
    ManaCrystalMgr.Get().AddTempManaCrystals(tag);
    ManaCrystalMgr.Get().UpdateSpentMana(tag3);
    ManaCrystalMgr.Get().MarkCrystalsOwedForOverload(tag4);
    ManaCrystalMgr.Get().SetCrystalsLockedForOverload(tag5);
    ManaCrystalMgr.Get().ResetUnresolvedManaToBeReadied();
}
```

水晶管理器初始化时，一次性读取五个法力相关 tag。RESOURCES 用于 `AddManaCrystals(tag2, false)` 创建基础水晶数量——"false"表示不是临时水晶。

### ManaCounter.cs — 法力计数显示（行：172-188）

```csharp
if (!this.m_isGoldSackManaCounter)
{
    int tag = this.m_player.GetTag(GAME_TAG.RESOURCES);
    int numAvailableResources = this.m_player.GetNumAvailableResources();
    string text;
    if (this.OnlyShowCurrentResourceText(tag))
    {
        text = numAvailableResources.ToString();
    }
    else
    {
        text = GameStrings.Format("GAMEPLAY_MANA_COUNTER", new object[]
        {
            numAvailableResources,
            tag
        });
    }
```

ManaCounter 将 RESOURCES 作为总数显示（GAMEPLAY_MANA_COUNTER 格式化为 "可用/总数"）。当总水晶数较少时（如 0-1），只显示可用数。

### Player.cs — 对手法力监听（行：1746-1767）

```csharp
private void OnOpposingPlayerTagChanged(TagDelta change)
{
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.NUM_TURNS_LEFT)
    {
        if (tag != GAME_TAG.PLAYSTATE)
        {
            if (tag != GAME_TAG.RESOURCES)
            {
                if (tag != GAME_TAG.NUM_TURNS_LEFT)
                {
                    return;
                }
                // ... NUM_TURNS_LEFT handling
```

玩家也监听对手的 RESOURCES 变化。实际的处理在 `Player.OnTagChanged()` 的主分支中（行 1503），RESOURCES 变化会触发 `ManaCrystalMgr.Get().UpdateSpentMana()` 更新 UI。

### BaconTrinketBacker.cs — 酒馆战棋饰品法力显示（行：17-25）

```csharp
Player friendlySidePlayer = GameState.Get().GetFriendlySidePlayer();
if (friendlySidePlayer != null)
{
    this.m_coinText.Text = GameStrings.Format("GAMEPLAY_MANA_COUNTER", new object[]
    {
        friendlySidePlayer.GetNumAvailableResources(),
        friendlySidePlayer.GetTag(GAME_TAG.RESOURCES)
    });
}
```

酒馆战棋饰品（Trinket）界面也使用同样的 `GAMEPLAY_MANA_COUNTER` 格式显示当前可用法力/总法力。与 ManaCounter 使用相同的显示模式。

### TB_BaconShop_Tutorial.cs — 酒馆战棋商店教程（行：146-157）

```csharp
protected override IEnumerator OnShopPhase(bool expectStateChangeCallback)
{
    yield return base.ShowPopup("Shop", false);
    PlayerLeaderboardManager.Get().UpdateLayout(true);
    GameState.Get().GetOpposingSidePlayer().UpdateDisplayInfo();
    base.UpdateNameBanner();
    base.ShowTechLevelDisplay(true);
    int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.RESOURCES);
    TurnStartManager.Get().NotifyOfManaCrystalFilled(tag);
    yield return new WaitForSeconds(3f);
    yield break;
}
```

酒馆战棋教程在进入商店阶段时读取 RESOURCES，并通过 `TurnStartManager.NotifyOfManaCrystalFilled()` 播放法力水晶填满动画。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| TEMP_RESOURCES | 295 | 额外临时法力水晶；`GetNumAvailableResources()` 中 RESOURCES + TEMP_RESOURCES 为总法力 |
| RESOURCES_USED | 25 | 已消耗的法力水晶；计算公式中扣除 |
| OVERLOAD_OWED | 296 | 过载欠费（下回合将锁定的水晶数）；InitManaCrystalMgr 中一起初始化 |
| OVERLOAD_LOCKED | 393 | 当前已锁定的过载水晶数；InitManaCrystalMgr 中一起初始化 |

## 值语义

**类型**：数值

| 值 | 含义 |
|----|------|
| 0 | 初始状态或第一回合开始前 |
| 1-10 | 标准模式中每个回合的总法力水晶数，逐回合递增 |
| >10 | 某些效果可以突破 10 上限 |
