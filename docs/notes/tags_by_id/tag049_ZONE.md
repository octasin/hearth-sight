# ZONE (49)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, SetTag], 18 files, 36 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

ZONE 是每个实体的核心状态 tag，表示实体当前所在的区域。值类型是 `TAG_ZONE` 枚举。每个实体在游戏中的位置完全由 ZONE 决定——手牌、牌库、战场、坟场、奥秘区等。

ZONE 是客户端最频繁读取的 tag 之一。区域管理（ZoneMgr）通过监听 ZONE + CONTROLLER + FAKE_ZONE 的变化来维护每个区域的实体列表。ZONE 变化触发卡牌在区域间移动的动画和视觉过渡。

### 值的来源

服务端通过 `HistShowEntity`/`HistHideEntity`/`HistTagChange` 等 power history 条目写入 ZONE 值。客户端在以下场景中写入：
- `Entity.OnHideEntity()` — 实体被隐藏时，从 hideEntity 的 Zone 字段写入
- `GameUtils.ApplyHideEntity()` — 同样是 hideEntity 处理
- `GameState.OnEarlyConcedeHideEntity()` — 提前认输时隐藏实体
- `ZoneMgr.PredictZoneByApplyingTag()` — 在 zone 预测流程中应用 tag change

### 生命周期

- **写入**：服务端推送（主要的 zone transition）；客户端在 hideEntity 处理时写入
- **读取**：几乎整个 UI 层都读——Actor 判断 card 显示方式、GameEntity 判断鼠标悬停大卡显示、HistoryManager 判断历史记录显示、TooltipPanelManager 判断提示面板
- **变化**：随实体移动频繁变化——每个实体在对局中可能多次改变 ZONE（手牌→战场→坟场等）
- **重连恢复**：实体隐藏和重连时会重新设置 ZONE

## 代码引用

### Entity.cs — `OnHideEntity()`（行：59-68）

```csharp
public void OnHideEntity(Network.HistHideEntity hideEntity)
{
    this.SetTagAndHandleChange<int>(GAME_TAG.ZONE, hideEntity.Zone);
    EntityDef entityDef = this.GetEntityDef();
    base.SetTag(GAME_TAG.ATK, entityDef.GetATK());
    base.SetTag(GAME_TAG.HEALTH, entityDef.GetHealth());
    base.SetTag(GAME_TAG.COST, entityDef.GetCost());
    base.SetTag(GAME_TAG.DAMAGE, 0);
    base.SetCardId(null);
}
```

实体被隐藏（对手手牌、对手牌库等）时，ZONE 被设为 hideEntity 指定的区域（通常是 `HAND` 或 `DECK`）。同时重置 ATK/HEALTH/COST/DAMAGE 为定义值，清除 cardId。

### Entity.cs — `OnRealTimeTagChanged()` ZONE 分支（行：149-160）

```csharp
case GAME_TAG.ATK:
    this.SetRealTimeAttack(change.Value);
    return;
case GAME_TAG.COST:
    this.SetRealTimeCost(change.Value);
    return;
case GAME_TAG.ZONE:
    this.SetRealTimeZone(change.Value);
    return;
case GAME_TAG.CONTROLLER:
    this.m_queuedRealTimeControllerTagChangeCount++;
    return;
```

在实时 tag 变化处理中，ZONE 与 ATK、COST、CONTROLLER 并列为核心实时 tag。ZONE 变化调用 `SetRealTimeZone()` 立即更新。

### Entity.cs — HandleTagChange（由 OnTagChanged 调用）中的 ZONE 检查（行：786-800）

```csharp
private void HandleTagChange(TagDelta change)
{
    GAME_TAG tag = (GAME_TAG)change.tag;
    if (tag <= GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED)
    {
        if (tag <= GAME_TAG.HERO_POWER)
        {
            if (tag <= GAME_TAG.CONTROLLER)
            {
                if (tag != GAME_TAG.ATTACHED)
                {
                    if (tag != GAME_TAG.ZONE)
                    {
                        if (tag != GAME_TAG.CONTROLLER)
                        {
                            return;
```

Entity.HandleTagChange（由 OnTagChanged 调用）的超长 switch 中，ZONE 与 ATTACHED、CONTROLLER 一起位于最外层的分支组中。ZONE 变化在此方法中触发 Actor/卡牌层面的视觉更新。

### EntityBase.cs — `GetZone()`（行：878-886）

```csharp
public TAG_ZONE GetZone()
{
    TAG_ZONE tag = (TAG_ZONE)this.GetTag(GAME_TAG.FAKE_ZONE);
    if (tag != TAG_ZONE.INVALID)
    {
        return tag;
    }
    return (TAG_ZONE)this.GetTag(GAME_TAG.ZONE);
}
```

`GetZone()` 是获取实体区域的权威方法。它优先检查 FAKE_ZONE——如果该值非 INVALID，返回 FAKE_ZONE；否则返回真正的 ZONE。这意味着 FAKE_ZONE 可以"覆盖"实体的视觉区域（如观战模式下显示对手视角）。

### ZoneMgr.cs — `PredictZoneByApplyingTag()`（行：1006-1031）

```csharp
private void PredictZoneByApplyingTag(ZoneMgr.TempZone tempZone, global::Entity tempEntity, GAME_TAG tag, int val)
{
    if (tempEntity == null)
    {
        return;
    }
    if (tag != GAME_TAG.ZONE && tag != GAME_TAG.CONTROLLER && tag != GAME_TAG.FAKE_ZONE && tag != GAME_TAG.FAKE_CONTROLLER)
    {
        tempEntity.SetTag(tag, val);
        return;
    }
    Zone zone = tempZone.GetZone();
    bool flag = tempEntity.GetZone() == zone.m_ServerTag;
    bool flag2 = tempEntity.GetControllerId() == zone.GetControllerId();
    if (flag && flag2)
    {
        tempZone.RemoveEntity(tempEntity);
    }
    tempEntity.SetTag(tag, val);
    bool flag3 = tempEntity.GetZone() == zone.m_ServerTag;
    flag2 = (tempEntity.GetControllerId() == zone.GetControllerId());
    if (flag3 && flag2)
    {
        tempZone.AddEntity(tempEntity);
    }
}
```

ZoneMgr 在预测 zone 变化时，将 ZONE、CONTROLLER、FAKE_ZONE、FAKE_CONTROLLER 四个 tag 视为"区域决定性 tag"——这些 tag 的变化会导致实体从一个区域移动到另一个区域。其他 tag 只是被 apply，不触发区域迁移。

### ZoneMgr.cs — `FindZoneChange()` 中的 ZONE/ZONE_POSITION/CONTROLLER 检查（行：1379-1398）

```csharp
foreach (Network.Entity.Tag tag in entity.Tags)
{
    GAME_TAG name = (GAME_TAG)tag.Name;
    if (name <= GAME_TAG.ZONE_POSITION)
    {
        if (name != GAME_TAG.ZONE)
        {
            if (name == GAME_TAG.CONTROLLER)
            {
                goto IL_BF;
            }
            if (name != GAME_TAG.ZONE_POSITION)
            {
                continue;
            }
            goto IL_BA;
        }
    }
    else if (name != GAME_TAG.FAKE_ZONE)
    {
```

在确定区域切换事件时，ZoneMgr 检查实体 tags 中的 ZONE、CONTROLLER、ZONE_POSITION、FAKE_ZONE。这些 tag 共同决定实体的最终目标和当前位置。

### GameEntity.cs — `GetExtraMouseOverBigCardEntity()`（行：1521-1533）

```csharp
public virtual Entity GetExtraMouseOverBigCardEntity(Entity source)
{
    if (source == null || (source.GetTag<TAG_ZONE>(GAME_TAG.ZONE) != TAG_ZONE.PLAY && source.GetTag<TAG_ZONE>(GAME_TAG.ZONE) != TAG_ZONE.SECRET))
    {
        return null;
    }
    int tag = source.GetTag(GAME_TAG.DISPLAY_ENTITY_IN_PLAY_ID);
    Entity result = null;
    GameState gameState = GameState.Get();
    if (gameState != null)
    {
        result = gameState.GetEntity(tag);
```

鼠标悬停大卡显示只有在实体处于 PLAY（战场）或 SECRET（奥秘区）时才触发。其他区域（手牌、牌库等）不显示额外的大卡信息。

### Actor.cs — DIVINE_SHIELD 死亡特效（行：5718-5726）

```csharp
if (entity.GetTag(GAME_TAG.ZONE) == 6)
{
    if (this.m_divineShieldFunction != null)
    {
        base.StopCoroutine(this.m_divineShieldFunction);
    }
    this.ActivateSpellDeathState(SpellType.DIVINE_SHIELD);
    return;
}
```

实体处于区域 6（即 TAG_ZONE.SETASIDE，暂存区）时，如果神圣护盾变化，直接播放 DEATH 状态而非更新视觉效果——实体不在任何可见区域（SETASIDE 用于临时隐藏/过渡），无需更新视觉。

### Actor.cs — 替代费用激活（行：7146-7172）

```csharp
public void ActivateAlternateCost()
{
    TAG_CARD_ALTERNATE_COST tag = this.GetEntity().GetTag<TAG_CARD_ALTERNATE_COST>(GAME_TAG.CARD_ALTERNATE_COST);
    TAG_ZONE tag2 = this.GetEntity().GetTag<TAG_ZONE>(GAME_TAG.ZONE);
    if (this.m_lastCardAlternateCostType == tag && this.m_lastCardAlternateCostZone == tag2)
    {
        return;
    }
    SpellType spellTypeFromAlternateCostType = this.GetSpellTypeFromAlternateCostType(this.m_lastCardAlternateCostType);
    this.ActivateSpellDeathState(spellTypeFromAlternateCostType);
    this.m_lastCardAlternateCostType = tag;
    this.m_lastCardAlternateCostZone = tag2;
    SpellType spellTypeFromAlternateCostType2 = this.GetSpellTypeFromAlternateCostType(this.m_lastCardAlternateCostType);
    this.ActivateSpellBirthState(spellTypeFromAlternateCostType2);
}
```

卡牌替代费用（如鲜血/尸体费用）的视觉切换需要知道当前 ZONE，因为不同区域的费用显示方式不同。ZONE 和 CARD_ALTERNATE_COST 组合作为缓存的 key——只有两者之一变化时才更新视觉。

### GameUtils.cs — `ApplyHideEntity()`（行：1534-1537）

```csharp
public static void ApplyHideEntity(global::Entity entity, Network.HistHideEntity hideEntity)
{
    entity.SetTag(GAME_TAG.ZONE, hideEntity.Zone);
}
```

通用的 hideEntity 处理——直接将 hideEntity 中的 Zone 值写入实体。这是实体的标准隐藏流程。

### GameState.cs — `OnEarlyConcedeHideEntity()`（行：4310-4321）

```csharp
public bool OnEarlyConcedeHideEntity(Network.HistHideEntity hideEntity)
{
    global::Entity entity = this.GetEntity(hideEntity.Entity);
    if (entity == null)
    {
        Log.Power.PrintWarning("GameState.OnEarlyConcedeHideEntity() - WARNING entity {0} DOES NOT EXIST! zone={1}", new object[]
        {
            hideEntity.Entity,
            hideEntity.Zone
        });
        return false;
    }
    entity.SetTag(GAME_TAG.ZONE, hideEntity.Zone);
    return true;
}
```

提前认输时的 hideEntity 处理——与标准流程相同，但增加了实体不存在的警告日志。

### HistoryManager.cs — 创建假实体（行：73-87 / 103-111 / 120-123）

```csharp
// CreateHistoryCardsEntity
entity2.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);

// CreateFakeEntity
entity2.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);

// CreateFakeHiddenEntity
entity.SetTag<TAG_ZONE>(GAME_TAG.ZONE, TAG_ZONE.HAND);
```

历史记录管理器创建假实体（用于显示对手打出过的卡牌等）时，统一将 ZONE 设为 `TAG_ZONE.HAND`。这些实体不是真实的游戏实体——它们只存在于历史记录的 UI 展示中。

### PowerTaskList.cs — 历史记录显示判断（行：1470-1479）

```csharp
if (name == GAME_TAG.ZONE && (tag2.Value == 1 || tag2.Value == 7))
{
    flag9 = true;
}
else if (name == GAME_TAG.DISPLAYED_CREATOR && list != null && list.Contains(tag2.Value))
{
    flag10 = true;
}
// ... if (!flag8 && (flag9 || flag10))
```

PowerTaskList 中判断某个 changeEntity 是否应该显示在历史记录中：实体区域变为 PLAY (1) 或 SECRET (7) 时标记为应该显示。

### Tags.cs — DebugTagValue（行：21-34）

```csharp
if (game_TAG <= GAME_TAG.ZONE)
{
    if (game_TAG == GAME_TAG.PLAYSTATE)
    {
        goto IL_F9;
    }
    if (game_TAG == GAME_TAG.STEP)
    {
        goto IL_DC;
    }
    if (game_TAG != GAME_TAG.ZONE)
    {
        goto IL_1DA;
    }
}
```

调试工具 Tags.cs 中，ZONE 是一个特殊处理的 tag——有专门的格式化分支用于显示其 TAG_ZONE 枚举值。

### RewindGameSpellController.cs — `GetPriorityTagsList()`（行：185-198）

```csharp
private List<GAME_TAG> GetPriorityTagsList()
{
    List<GAME_TAG> list = new List<GAME_TAG>
    {
        GAME_TAG.ZONE,
        GAME_TAG.ZONE_POSITION,
        GAME_TAG.DAMAGE,
        GAME_TAG.HEALTH,
        GAME_TAG.ATK,
        GAME_TAG.SILENCED,
        GAME_TAG.IMMUNE,
        GAME_TAG.DIVINE_SHIELD,
        GAME_TAG.TAUNT,
        GAME_TAG.REBORN,
```

时光倒流法术（Rewind）在应用回滚 tag 变化时，ZONE 排在优先级列表的第一位——必须在其他 tag 之前应用，确保实体先在正确的区域才能继续处理其他状态。

### SuperSpell.cs — `GenerateCreatedCardsTargets()`（行：1448-1457）

```csharp
TAG_ZONE tag = entity.GetTag<TAG_ZONE>(GAME_TAG.ZONE);
if ((onlyAffectZone == TAG_ZONE.INVALID || tag == onlyAffectZone) && tag != TAG_ZONE.LETTUCE_ABILITY)
{
    if (tag == TAG_ZONE.SETASIDE)
    {
        this.m_createCardsInSetAside.Add(id);
    }
    else if (!onlyMinions || entity.GetCardType() == TAG_CARDTYPE.MINION)
    {
        Card card = entity.GetCard();
```

SuperSpell（法术效果基类）在生成"已创建的卡牌"目标列表时，根据 ZONE 分类处理：SETASIDE 区的实体放入专门列表，其他区域的实体按规则加入创建卡牌列表。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FAKE_ZONE | 1702 | 覆盖真实 ZONE 的"视觉区域"；EntityBase.GetZone() 优先返回 FAKE_ZONE；ZoneMgr 中两者共同决定区域迁移 |
| CONTROLLER | 50 | ZoneMgr 中 ZONE + CONTROLLER 共同决定实体归属哪个区域实例（己方手牌 vs 对手手牌等） |
| ZONE_POSITION | 263 | 实体在区域内的排序位置（手牌从左到右第几张、战场位置等）；ZoneMgr 中与 ZONE 同时检查 |
| FAKE_CONTROLLER | 2032 | 与 FAKE_ZONE 配合，覆盖真实的 CONTROLLER（观战模式等场景） |
| ENTITY_ID | 53 | ZoneMgr 通过 ENTITY_ID 查找实体来应用 ZONE 变化 |

## 值语义

**类型**：枚举（TAG_ZONE）

| 值 | 枚举名 | 含义 |
|----|--------|------|
| 0 | INVALID | 无效/未初始化 |
| 1 | PLAY | 战场（己方可见） |
| 2 | DECK | 牌库 |
| 3 | HAND | 手牌（己方可见） |
| 4 | GRAVEYARD | 坟场 |
| 5 | REMOVEDFROMGAME | 已从游戏中移除 |
| 6 | SETASIDE | 暂存区（不在任何可见区域） |
| 7 | SECRET | 奥秘区 |
