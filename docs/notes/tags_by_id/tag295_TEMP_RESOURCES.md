# TEMP_RESOURCES (295)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 file, 6 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

TEMP_RESOURCES 是挂在 Player 实体上的临时法力水晶（temporary mana crystals）计数 tag。临时法力水晶是当前回合限定的额外法力资源——回合结束时清空。

客户端通过 `GetNumAvailableResources()` 读取 TEMP_RESOURCES，与 RESOURCES（永久法力）、RESOURCES_USED（已消耗法力）共同计算当前可用法力：`available = RESOURCES + TEMP_RESOURCES - RESOURCES_USED`。ManCrystalMgr 通过 `InitManaCrystalMgr()` 读取 TEMP_RESOURCES 值调用 `AddTempManaCrystals` 渲染临时水晶 UI。

TEMP_RESOURCES 变化时（OnRealTimeTagChanged / OnTagChanged 链），客户端通过 `SetRealTimeTempMana()` 更新实时缓存，并根据变化量 delta 动态 `AddTempManaCrystal` 或 `DestroyTempManaCrystal`——增删法力水晶 UI 对象。

写入方未在客户端代码中——临时法力水晶的获得（卡牌效果如"获得一个法力水晶，仅本回合"）由服务端结算写入。

### 值的来源

服务端写入。dbf 无记录（纯运行时 tag，所有玩家通用）。临时法力由卡牌效果提供，具体来源卡牌未在客户端代码或 dbf 中直接关联到此 tag。

### 生命周期

每回合由服务端结算更新。回合内随卡牌效果增减，回合结束时服务端清零。客户端函数逻辑处理增减 delta——正值创建新临时水晶 UI，负值销毁水晶。

## 代码引用

### Player.cs — `InitRealTimeValues()`（行：384-402）
```csharp
public override void InitRealTimeValues(List<Network.Entity.Tag> tags)
{
    base.InitRealTimeValues(tags);
    foreach (Network.Entity.Tag tag in tags)
    {
        GAME_TAG name = (GAME_TAG)tag.Name;
        if (name != GAME_TAG.COMBO_ACTIVE)
        {
            if (name == GAME_TAG.TEMP_RESOURCES)
            {
                this.SetRealTimeTempMana(tag.Value);
            }
        }
        else
        {
            this.SetRealTimeComboActive(tag.Value);
        }
    }
}
```
实体初始化时的批量 tag 加载——TEMP_RESOURCES 被识别并调用 `SetRealTimeTempMana` 写入实时缓存。

### Player.cs — `GetNumAvailableResources()`（行：405-412）
```csharp
public int GetNumAvailableResources()
{
    int tag = base.GetTag(GAME_TAG.TEMP_RESOURCES);
    int tag2 = base.GetTag(GAME_TAG.RESOURCES);
    int tag3 = base.GetTag(GAME_TAG.RESOURCES_USED);
    int num = tag2 + tag - tag3 - this.m_queuedSpentMana - this.m_usedTempMana;
    if (num >= 0)
```
核心可用法力计算：总法力 = 永久水晶 + 临时水晶 - 已消耗水晶 - 队列消耗 - 已用临时法力。

### Player.cs — `OnRealTimeTagChanged()`（行：1043-1047）
```csharp
if (tag == GAME_TAG.TEMP_RESOURCES)
{
    this.SetRealTimeTempMana(change.Value);
    return;
}
```
实时 tag 变更处理——TEMP_RESOURCES 变化时直接更新 `SetRealTimeTempMana` 缓存。

### Player.cs — TEMP_RESOURCES 变化处理（行：1554-1593）
```csharp
if (tag != GAME_TAG.TEMP_RESOURCES)
{
    if (tag != GAME_TAG.OVERLOAD_OWED)
    {
        return;
    }
    this.HandleSameTurnOverloadChanged(change.newValue - change.oldValue);
    return;
}
else
{
    int num3 = change.oldValue - this.m_usedTempMana;
    int num4 = change.newValue - change.oldValue;
    if (num4 < 0)
    {
        this.m_usedTempMana += num4;
    }
    if (this.m_usedTempMana < 0)
    {
        this.m_usedTempMana = 0;
    }
    if (num3 < 0)
    {
        num3 = 0;
    }
    int num5 = change.newValue - num3 - this.m_usedTempMana;
    if (num5 > 0)
    {
        this.AddTempManaCrystal(num5);
    }
    else
    {
        this.DestroyTempManaCrystal(-num5);
    }
    PlayerEnchantmentMgr playerEnchantmentMgr2 = PlayerEnchantmentMgr.Get();
    ...
}
```
OnTagChanged 链中 TEMP_RESOURCES 变化的核心处理逻辑：计算真实可用临时法力变化量，正向则调用 `AddTempManaCrystal` 创建水晶 UI，负向则调用 `DestroyTempManaCrystal` 移除水晶 UI。同时在 delta 为负时调整 `m_usedTempMana` 追踪已消耗的临时法力。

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
法力水晶管理器初始化——读取 TEMP_RESOURCES 值，调用 `AddTempManaCrystals` 渲染对应的临时法力水晶 UI。

### Player.cs — OnTagChanged 链（行：1139）
```csharp
if (tag != GAME_TAG.TEMP_RESOURCES)
{
    if (tag != GAME_TAG.MULLIGAN_STATE)
    {
        return;
    }
```
OnTagChanged 中 TEMP_RESOURCES 作为分支判断——匹配后进入后续的 TEMP_RESOURCES 变化处理逻辑（行 1554+）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| RESOURCES | 94 | 永久法力水晶数——与 TEMP_RESOURCES 在 `GetNumAvailableResources()` 和 `InitManaCrystalMgr()` 中联合读取 |
| RESOURCES_USED | 95 | 已消耗法力数——与 TEMP_RESOURCES / RESOURCES 共同计算可用法力 |
| OVERLOAD_OWED | 197 | 同属 OnTagChanged 分支中 TEMP_RESOURCES 的相邻处理——过载欠费与临时法力在同一个 `else if` 块内 |
| COMBO_ACTIVE | 57 | 同属 `InitRealTimeValues` 中 TEMP_RESOURCES 的相邻处理分支 |

## 值语义

**类型**：整数（≥ 0）。0 = 无临时法力水晶；正值 = 当前可用的临时法力水晶数量（每回合结束时清零）。
