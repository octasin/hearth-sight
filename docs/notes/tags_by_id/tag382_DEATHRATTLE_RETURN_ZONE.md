# DEATHRATTLE_RETURN_ZONE (382)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag, HasTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

DEATHRATTLE_RETURN_ZONE 是一个运行时 tag，存储卡牌通过亡语（Deathrattle）效果"复生"后应返回的目标区域（TAG_ZONE 枚举值——如 DECK（牌库）、HAND（手牌）、PLAY（战场））。当亡语触发后卡牌不进入坟场而是回到其他区域时（如"亡语：将该随从移回你的手牌"），power 脚本会将此 tag 设为目标区域值。

客户端读取此 tag 来控制区域过渡动画和音效：
- 在 `Card.cs` 中两个区域过渡方法内（块 A 和块 B 分属不同方法，逻辑相同），检查 `HasTag(DEATHRATTLE_RETURN_ZONE)` 结合 `DoesCardReturnFromGraveyard()` 判断是否需要执行亡语返回的区域过渡逻辑。读取 tag 值确定目标区域，通过 `ZoneMgr.FindZoneForTags()` 定位实际 Zone 对象，设置布局阻塞器并触发视觉过渡。
- 在 `DeathSpellController.CanPlayDeathSound()` 中，排除携带此 tag 的实体——卡牌并未真正"死亡"，因此不播放死亡音效。

**值的来源**：运行时由 power 脚本写入，dbf 中无静态记录（`_query_dbf_tag.py` 返回 0 条记录）。写入方未在客户端代码中——SetTag 调用不在当前 2 个引用文件的搜索范围内，推测写入由服务端执行。

**写入方**：客户端代码中未发现 SetTag 调用。触发条件由服务端 power 脚本决定——当一张卡牌的亡语效果包含"将本随从返回至某区域"时，服务端写入目标区域值。

**读取方**：
- `Card.cs`：在两个区域过渡路径中（`ZoneTransitionToFinalZone` 和类似逻辑），通过 HasTag 检查 + GetTag 读取目标区域，驱动视觉过渡
- `DeathSpellController.cs`：在判断是否播放死亡音效时，通过 HasTag 排除亡语返回的卡牌

## 代码引用

### Card.cs — 区域过渡处理块 A（行：7238-7256）
```csharp
if (this.m_entity.HasTag(GAME_TAG.DEATHRATTLE_RETURN_ZONE) && this.DoesCardReturnFromGraveyard())
{
    this.m_playZoneBlockerSide = new global::Player.Side?(this.m_prevZone.m_Side);
    if (!this.m_entity.IsWeapon())
    {
        this.m_prevZone.AddLayoutBlocker();
    }
    this.m_goingThroughDeathrattleReturnfromGraveyard = true;
    TAG_ZONE tag = this.m_entity.GetTag<TAG_ZONE>(GAME_TAG.DEATHRATTLE_RETURN_ZONE);
    int cardFutureController = this.GetCardFutureController();
    Zone zone = ZoneMgr.Get().FindZoneForTags(cardFutureController, tag, this.m_entity.GetCardType(), this.m_entity);
    if (zone is ZoneDeck)
    {
        zone.AddLayoutBlocker();
    }
    this.m_actorWaitingToBeReplaced = oldActor;
    this.m_actor.Hide();
    transitionHandled = true;
    this.m_actorReady = true;
}
```
当实体同时拥有此 tag 且 `DoesCardReturnFromGraveyard()` 为真时，执行亡语返回的区域过渡：从 tag 值获取目标 TAG_ZONE，通过 ZoneMgr 查找对应 Zone，设置布局阻塞器（防止过渡期间布局抖动），隐藏当前 actor 并标记过渡已处理。

### Card.cs — 区域过渡处理块 B（行：7901-7919）
```csharp
if (this.m_entity.HasTag(GAME_TAG.DEATHRATTLE_RETURN_ZONE) && this.DoesCardReturnFromGraveyard())
{
    this.m_playZoneBlockerSide = new global::Player.Side?(this.m_prevZone.m_Side);
    if (!this.m_entity.IsWeapon())
    {
        this.m_prevZone.AddLayoutBlocker();
    }
    this.m_goingThroughDeathrattleReturnfromGraveyard = true;
    TAG_ZONE tag = this.m_entity.GetTag<TAG_ZONE>(GAME_TAG.DEATHRATTLE_RETURN_ZONE);
    int cardFutureController = this.GetCardFutureController();
    Zone zone = ZoneMgr.Get().FindZoneForTags(cardFutureController, tag, this.m_entity.GetCardType(), this.m_entity);
    if (zone is ZoneDeck)
    {
        zone.AddLayoutBlocker();
    }
    this.m_actorWaitingToBeReplaced = oldActor;
    this.m_actor.Hide();
    flag = true;
    this.m_actorReady = true;
}
```
与块 A 逻辑完全相同，位于 Card.cs 中另一区域过渡方法（不同的入口点，触发时机可能略有不同）。同样读取 tag 值确定目标区域并执行视觉过渡。

### DeathSpellController.cs — `CanPlayDeathSound()`（行：124-126）
```csharp
private bool CanPlayDeathSound(Entity entity)
{
    return !entity.HasTag(GAME_TAG.DEATHRATTLE_RETURN_ZONE) && !entity.HasTag(GAME_TAG.SUPPRESS_DEATH_SOUND);
}
```
死亡音效播放的守卫方法。如果实体带有 DEATHRATTLE_RETURN_ZONE tag（即卡牌会亡语返回而非真正死亡），则不播放死亡音效——视觉和音效上均表现为"离开战场"而非"死亡"。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| SUPPRESS_DEATH_SOUND | 959 | 同一守卫方法（`CanPlayDeathSound`）中的同级条件，共同控制死亡音效抑制 |
| ZONE | 49 | 区域变更后的 tag，此 tag 决定目标区域后 ZONE 将被更新为对应值 |

## 值语义

**类型**：枚举（TAG_ZONE 值）

| 值 | 含义 |
|----|------|
| 对应 TAG_ZONE 的枚举值 | 亡语返回的目标区域——DECK、HAND、PLAY 等。由 power 脚本指定具体区域 |

dbf 中无静态记录，值完全由服务端运行时决定。确切的值域和分布无法从客户端代码获得。
