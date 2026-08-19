# RESOURCES (26)

> **Tier 1** | 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 4 files, 7 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> depth: standard

## 机制

存储玩家当前拥有的法力水晶总数（最大值，非当前可用值）。这是挂在 Player 实体上的核心资源 tag。

客户端在计算可用法力时使用的公式为：`RESOURCES + TEMP_RESOURCES - RESOURCES_USED - 队列中待消耗法力 - 已用临时法力`。即 RESOURCES 是法力水晶的"总额度"，实际可用量还需要减去已消耗的部分并加上临时水晶。

RESOURCES 的变化触发法力水晶 UI 的更新（`ManaCrystalMgr.AddManaCrystals`），而 RESOURCES_USED 的变化触发消耗水晶的动画。RESOURCES 本身的变更事件在 Player 的 tag 变更处理中被跳过默认处理——法力水晶的 UI 更新走专门的 `ManaCrystalMgr` 通道。

值的来源：服务端在回合开始时（`MAIN_RESOURCE` 阶段）增长法力水晶，通过 `Network.HistTagChange` 下发到客户端。dbf 无静态记录。

## 代码引用

### GAME_TAG.cs — 枚举定义（行：195）
```csharp
RESOURCES = 26,
```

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

可用法力 = RESOURCES + TEMP_RESOURCES - RESOURCES_USED - 队列待耗法力 - 已用临时法力。RESOURCES 是法力的基础额度。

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

法力水晶管理器初始化时，读取 RESOURCES 值来创建对应数量的法力水晶 UI 组件。

### ManaCounter.cs — `UpdateManaCounter()`（行：174）

```csharp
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
```

法力计数器 UI：读取 RESOURCES 和可用资源数，格式化为显示文本（如 "3/5" 表示可用/总额）。

### BaconTrinketBacker.cs — tavern coin 显示（行：23）

```csharp
this.m_coinText.Text = GameStrings.Format("GAMEPLAY_MANA_COUNTER", new object[]
{
    friendlySidePlayer.GetNumAvailableResources(),
    friendlySidePlayer.GetTag(GAME_TAG.RESOURCES)
});
```

酒馆战棋饰品面板中，同样读取 RESOURCES 来显示法力/铸币计数。

### Player.cs — 己方 tag 变更处理（行：1503）

```csharp
if (tag != GAME_TAG.RESOURCES)
{
    if (tag != GAME_TAG.NUM_TURNS_LEFT)
    {
        return;
    }
    // ... 处理额外回合
```

Player 自身的 tag 变更处理中，RESOURCES 变化被跳过——法力水晶的 UI 更新走专门的 `ManaCrystalMgr` 通道，不在此处处理。

### Player.cs — 对手 tag 变更处理（行：1753）

```csharp
if (tag != GAME_TAG.RESOURCES)
{
    if (tag != GAME_TAG.NUM_TURNS_LEFT)
    {
        return;
    }
    TurnStartManager turnStartManager = TurnStartManager.Get();
```

对手的 Player tag 变更处理中，同样跳过 RESOURCES 变化——己方只关心对手的额外回合，不关心对手的法力水晶变化。

### TB_BaconShop_Tutorial.cs — `OnShopPhase()`（行：153）

```csharp
int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.RESOURCES);
TurnStartManager.Get().NotifyOfManaCrystalFilled(tag);
```

酒馆战棋教程的商店阶段：读取 RESOURCES 值通知回合开始管理器法力水晶已填充。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| RESOURCES_USED | 25 | 已消耗的法力水晶——`GetNumAvailableResources()` 中与 RESOURCES 组合计算可用法力 |
| TEMP_RESOURCES | 295 | 临时法力水晶（如幸运币）——加在 RESOURCES 之上组成总额 |
| OVERLOAD_OWED | 296 | 过载欠款——`InitManaCrystalMgr` 中与 RESOURCES 一同初始化 |
| OVERLOAD_LOCKED | 393 | 过载锁定的水晶——`InitManaCrystalMgr` 中与 RESOURCES 一同初始化 |

## 值语义

**类型**：数值（int，法力水晶数量）

| 值 | 含义 |
|----|------|
| 0-10（标准模式） | 当前最大法力水晶数。每回合 +1，上限 10 |
| >10 | 通过特殊效果（如注能）可能超过 10 |

## dbf 数据

dbf 无记录——纯运行时 tag，由服务端在回合开始时增长并下发。
