# OVERLOAD_OWED (296)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 4 files, 9 call sites
> `_query_dbf_tag.py` → 1 record (CARD_TAG) | `_query_card_tag.py` → 1 card

## 机制

OVERLOAD_OWED 是挂在 Player 实体上的"过载欠费"计数 tag——记录下回合将被锁定的法力水晶数量。当过载卡牌被使用时，服务端将此值设置为该卡牌的过载量，下一回合开始时通过 ManaCrystalMgr 锁定对应数量的法力水晶。

客户端通过三个渠道消费这个 tag：
- **UI 提示**：InputManager 读取对手的 OVERLOAD_OWED 值，在法力水晶 tooltip 中显示"对手下回合将锁定 N 个法力水晶"（友好玩家的 tooltip 同样读取此值）
- **水晶渲染**：ManaCrystalMgr 在更新水晶状态时，使用 `MarkCrystalsOwedForOverload` 标记欠费水晶（被标记的水晶用特殊视觉区分）
- **法力初始化**：InitManaCrystalMgr 读取 OVERLOAD_OWED，连同 RESOURCES、TEMP_RESOURCES、OVERLOAD_LOCKED 一起初始化 ManaCrystalMgr

此外，TRL_Dungeon_Boss_201h（Rumble Run 地下城 Boss）通过 HasTag 检查 OVERLOAD_OWED 来触发特殊的过载语音彩蛋。

写入方未在客户端代码中——过载值由服务端根据卡牌的过载效果计算并写入。

### 值的来源

服务端写入。当过载卡牌被施放时，服务端将该卡牌的过载量累加到 OVERLOAD_OWED。dbf 中仅 1 条 CARD_TAG 记录（cardId 77996，值 2）——绝大多数过载由卡牌效果动态产生，非静态 dbf 配置。

### 生命周期

本回合施放过载卡牌 → 服务端设置 OVERLOAD_OWED → 客户端 tooltip 显示"下回合将锁定 N 个水晶" → 推测下回合开始时服务端将 OVERLOAD_OWED 转移到 OVERLOAD_LOCKED（客户端代码未展示此转移过程）→ 对应数量的法力水晶被实际锁定。

## 代码引用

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
法力水晶管理器初始化——OVERLOAD_OWED 被读取并通过 `MarkCrystalsOwedForOverload` 传递给 ManaCrystalMgr，用于视觉标记"欠费"水晶。

### ManaCrystalMgr.cs — `UpdatePermanentCrystalStates()`（行：620-641）
```csharp
private IEnumerator UpdatePermanentCrystalStates()
{
    while (this.m_numQueuedToReady > 0 || this.m_numCrystalsLoading > 0 ||
           this.m_numQueuedToSpend > 0)
    {
        yield return null;
    }
    int tag = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.RESOURCES_USED);
    int tag2 = GameState.Get().GetFriendlySidePlayer().GetTag(GAME_TAG.OVERLOAD_OWED);
    int num = 0;
    while (num < tag && num != this.m_permanentCrystals.Count)
    {
        if (this.m_permanentCrystals[num].state != ManaCrystal.State.USED)
        {
            this.m_permanentCrystals[num].state = ManaCrystal.State.USED;
        }
        num++;
    }
    ...
```
永久水晶状态更新协程——读取 OVERLOAD_OWED，配合 RESOURCES_USED 确定水晶的视觉状态（已消耗 vs 过载欠费标记）。

### Player.cs — `OnFriendlyPlayerTagChanged()`（行：1478-1485）
```csharp
private void OnFriendlyPlayerTagChanged(TagDelta change)
{
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.RED_MANA_CRYSTALS)
    {
        if (tag <= GAME_TAG.OVERLOAD_OWED)
        {
            if (tag <= GAME_TAG.NUM_TURNS_LEFT)
            {
```
OnFriendlyPlayerTagChanged 的分支链——OVERLOAD_OWED 作为条件判断出现在 tag 范围检查中，匹配后进入对应的变化处理逻辑。

### Player.cs — OnTagChanged 链（行：1556-1561）
```csharp
if (tag != GAME_TAG.OVERLOAD_OWED)
{
    return;
}
this.HandleSameTurnOverloadChanged(change.newValue - change.oldValue);
return;
```
OnTagChanged 中 OVERLOAD_OWED 变化时的处理——调用 `HandleSameTurnOverloadChanged` 处理同回合过载值的变化 delta。这与 TEMP_RESOURCES 在同一个 `else if` 块内并列处理。

### InputManager.cs — 敌方法力 tooltip（行：4933-4947）
```csharp
int num = (friendlySidePlayer != null) ?
    friendlySidePlayer.GetTag(GAME_TAG.OVERLOAD_LOCKED) : 0;
int num2 = (friendlySidePlayer != null) ?
    friendlySidePlayer.GetTag(GAME_TAG.OVERLOAD_OWED) : 0;
if (num > 0)
{
    headline = GameStrings.Format("GAMEPLAY_TOOLTIP_MANA_LOCKED_HEADLINE", ...);
    description = GameStrings.Format("GAMEPLAY_TOOLTIP_MANA_LOCKED_DESCRIPTION", ...);
}
else if (num2 > 0)
{
    headline = GameStrings.Format("GAMEPLAY_TOOLTIP_MANA_OVERLOAD_HEADLINE", ...);
    description = GameStrings.Format("GAMEPLAY_TOOLTIP_MANA_OVERLOAD_DESCRIPTION", ...);
}
```
友好玩家法力水晶的 tooltip 逻辑——优先显示 OVERLOAD_LOCKED（本回合已锁定），其次显示 OVERLOAD_OWED（下回合将锁定）。使用 `GAMEPLAY_TOOLTIP_MANA_OVERLOAD_*` 字符串格式化提示文本。

### InputManager.cs — 敌方过载提示（行：5231-5242, 5299-5307, 5338-5348）
```csharp
int tag = this.m_gameState.GetOpposingSidePlayer().GetTag(GAME_TAG.OVERLOAD_OWED);
if (zoneTooltipSettings.EnemyMana.Allowed && tag > 0)
{
    string headline3 = GameStrings.Get("GAMEPLAY_TOOLTIP_ENEMYOVERLOAD_HEADLINE");
    string description2 = GameStrings.Format("GAMEPLAY_TOOLTIP_ENEMYOVERLOAD_DESC",
        new object[] { tag });
    ...
}
```
三处 InputManager 代码（EnemyHandZoneMgr 三个 tooltip 方法）读取对手的 OVERLOAD_OWED 值——当 > 0 时在 tooltip 中显示敌方过载提示。这是玩家获取对手过载信息的主要 UI 路径。

### TRL_Dungeon_Boss_201h.cs — Boss 语音触发（行：206-209）
```csharp
else if (entity.HasTag(GAME_TAG.OVERLOAD_OWED))
{
    yield return base.PlayAndRemoveRandomLineOnlyOnce(enemyActor, this.m_OverloadLines);
}
```
Rumble Run Boss（201h）的实体行为——当打出的卡牌实体 HasTag(OVERLOAD_OWED) 时，播放过载相关的 Boss 语音彩蛋。HasTag 在此用于条件判断，非数值读取。

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 1 | 仅 1 张卡牌（cardId 77996）有静态 CARD_TAG 配置，值为 2 |

绝大多数过载卡牌的过载量由卡牌效果动态产生，不经过 dbf 的 CARD_TAG 静态配置。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| OVERLOAD_LOCKED | 297 | 过载管道的下一阶段——OVERLOAD_OWED（下回合将锁定）→ 回合开始 → OVERLOAD_LOCKED（本回合已锁定） |
| RESOURCES | 94 | 同属 InitManaCrystalMgr 中的法力水晶读取——OVERLOAD_OWED 通过 MarkCrystalsOwedForOverload 标记其中的欠费水晶 |
| TEMP_RESOURCES | 295 | 同属 OnTagChanged 的 `else if` 相邻分支——OVERLOAD_OWED 与 TEMP_RESOURCES 共享处理块 |
| RESOURCES_USED | 95 | 同属 ManaCrystalMgr.UpdatePermanentCrystalStates 读取——OVEDLOAD_OWED 与 RESOURCES_USED 共同确定水晶视觉状态 |

## 值语义

**类型**：整数（≥ 0）。0 = 无过载欠费；正值 = 下回合将被锁定的法力水晶数量（通常 1-3）。
