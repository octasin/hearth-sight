# DORMANT (1518)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 4 files, 6 call sites
> `_query_dbf_tag.py` → 208 records (CARD_TAG 207 + KEYWORD_TEXT 1) | `_query_card_tag.py` → 207 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

DORMANT（"休眠"）是炉石的关键词能力。具有 DORMANT 的随从在场上处于"休眠"状态——它占据一个随从格位，但不能攻击、不能被选为目标（类似 STEALTH + IMMUNE 的组合），经过指定回合数后自动"唤醒"（变为正常随从）。唤醒条件由卡牌单独定义（DORMANT_AWAKEN_CONDITION_ENCHANT）。

### 值的来源

主要来自 dbf CARD_TAG 静态配置（207 张卡牌，全部 value=1）。所有 207 条记录均为 isReferenceTag（100%），无一为 isPowerKeywordTag——说明 DORMANT 始终通过引用关联获得，而非卡牌自身关键词。KEYWORD_TEXT 提供本地化文本键 `GLOBAL_KEYWORD_DORMANT`。运行时由服务端控制唤醒逻辑（写入方未在客户端代码中暴露）。

### 生命周期

卡牌设计时在 dbf CARD_TAG 中配置为关联 tag。对局中，服务端在特定条件下设置 DORMANT（如卡牌入场时），经过指定回合后移除并唤醒。客户端在多个场景读取此 tag：实体状态查询（EntityBase.IsDormant）、tag 变更实时响应（Entity.OnRealTimeTagChanged → SetRealTimeIsDormant）、卡牌鼠标悬停交互（Card.cs 诺兹多姆休眠观察者效果）、随从视觉状态检查（Actor.cs 钻石卡特效屏蔽）。写入由服务端控制。

## 代码引用

### Actor.cs — `IsEntityStateBadForDiamondVisuals()`（行：1624）

```csharp
bool flag = this.m_entity.HasTag(GAME_TAG.FROZEN);
bool flag2 = this.m_entity.HasTag(GAME_TAG.REBORN);
bool flag3 = this.m_entity.HasTag(GAME_TAG.STEALTH);
bool flag4 = this.m_entity.HasTag(GAME_TAG.DORMANT);
bool flag5 = this.m_entity.HasTag(GAME_TAG.ENRAGED);
bool flag6 = this.m_entity.HasTag(GAME_TAG.IS_VAMPIRE);
global::Card card = this.GetCard();
if (card != null)
{
    Spell actorSpell = card.GetActorSpell(SpellType.DORMANT, false);
    if (actorSpell != null && actorSpell.GetActiveState() != SpellStateType.NONE)
    {
        flag4 = true;
    }
}
bool flag7 = false;
if (this.m_card != null && this.m_card.GetZone() is ZoneGraveyard)
{
    flag7 = true;
}
return flag || flag2 || flag3 || flag4 || flag5 || flag7 || flag6;
```

检查实体是否不适合显示钻石卡视觉特效。DORMANT 与 FROZEN、REBORN、STEALTH、ENRAGED、IS_VAMPIRE 并列。此外，如果实体有活跃的 DORMANT spell 特效，也视为休眠状态。

### Actor.cs — `IsEntityStateBadForHeroDiamondVisuals()`（行：1670）

```csharp
bool flag = this.m_entity.HasTag(GAME_TAG.ENRAGED);
bool flag2 = this.m_entity.HasTag(GAME_TAG.IS_VAMPIRE);
bool flag3 = this.m_entity.HasTag(GAME_TAG.HEAVILY_ARMORED);
bool flag4 = this.m_entity.HasTag(GAME_TAG.IMMUNE);
bool flag5 = this.m_entity.HasTag(GAME_TAG.ELUSIVE);
bool flag6 = this.m_entity.HasTag(GAME_TAG.DIVINE_SHIELD);
bool flag7 = this.m_entity.HasTag(GAME_TAG.STEALTH);
bool flag8 = this.m_entity.HasTag(GAME_TAG.FROZEN);
bool flag9 = this.m_entity.HasTag(GAME_TAG.SHADOWFORM);
bool flag10 = this.m_entity.HasTag(GAME_TAG.DORMANT);
global::Card card = this.GetCard();
if (card != null)
{
    Spell actorSpell = card.GetActorSpell(SpellType.DORMANT, false);
    if (actorSpell != null && actorSpell.GetActiveState() != SpellStateType.NONE)
    {
        flag10 = true;
    }
}
bool flag11 = false;
if (this.m_card != null && this.m_card.GetZone() is ZoneGraveyard)
{
    flag11 = true;
}
return flag || flag2 || flag3 || flag4 || flag5 || flag6 || flag7 || flag8 || flag9 || flag10 || flag11;
```

英雄钻石卡的视觉特效检查——与随从版类似，但检查的状态 tag 集合不同（多了 HEAVILY_ARMORED、IMMUNE、ELUSIVE、DIVINE_SHIELD、SHADOWFORM）。

### Card.cs — 鼠标悬停交互（行：453）

```csharp
if (this.m_entity.IsNozdormuDormantEffectWatcher() && this.m_entity.HasTag(GAME_TAG.DORMANT))
{
    ZoneMgr.Get().OnNozdormuWatcherEntityMousedOver();
}
```

在卡牌鼠标悬停处理中，如果实体既是诺兹多姆休眠效果观察者（IsNozdormuDormantEffectWatcher），又具有 DORMANT tag，则触发诺兹多姆观察者悬停效果通知 ZoneMgr。这是 DORMANT 在特定卡牌机制（诺兹多姆）中的交互消费点。

### Entity.cs — `OnRealTimeTagChanged()` tag 匹配（行：275、307）

```csharp
else if (tag <= GAME_TAG.NON_KEYWORD_POISONOUS)
{
    if (tag <= GAME_TAG.DORMANT)
    {
        // ... nested checks for PLAYER_LEADERBOARD_PLACE, PLAYER_TECH_LEVEL, PLAYER_TRIPLES ...
    }
}
```

```csharp
if (tag != GAME_TAG.DORMANT)
{
    return;
}
this.SetRealTimeIsDormant(change.Value);
return;
```

在实体的实时 tag 变更处理器 `OnRealTimeTagChanged` 中，DORMANT 被用作 tag 范围比较的边界值参与分支路由，同时有针对 DORMANT 的专属处理逻辑——调用 `SetRealTimeIsDormant` 更新客户端的休眠状态缓存。

### EntityBase.cs — `IsDormant()`（行：322）

```csharp
public bool IsDormant()
{
    return this.HasTag(GAME_TAG.DORMANT);
}
```

实体属性便捷查询方法。用 HasTag 检查 DORMANT 是否为真。这是布尔状态 tag 的标准查询模式。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| DORMANT_VISUAL | 1090 | 休眠的视觉表现 tag——与 DORMANT 配合使用控制休眠动画特效 |
| DORMANT_AWAKEN_CONDITION_ENCHANT | 1519 | 定义休眠唤醒条件的附魔 tag——指定 DORMANT 随从需要等待多少回合或满足什么条件才唤醒 |
| DORMANT_AWAKENED_THIS_TURN | 4606 | 标记本回合是否已触发过休眠唤醒——防止同一回合重复唤醒 |
| NOZDORMU_DORMANT_EFFECT_HELPER | 4409 | 诺兹多姆卡牌机制关联——Card.cs 中与 DORMANT 组合使用 |
| NOZDORMU_DORMANT_EFFECT_WATCHER | 4410 | 诺兹多姆卡牌机制关联——Card.cs 中 IsNozdormuDormantEffectWatcher 方法可能检查此 tag |
| FROZEN | 260 | Actor.cs 中同组检查的视觉状态 tag |
| STEALTH | 191 | Actor.cs 中同组检查的视觉状态 tag |
| REBORN | 1085 | Actor.cs 中同组检查的视觉状态 tag |
| ENRAGED | 212 | Actor.cs 中同组检查的视觉状态 tag |
| IS_VAMPIRE | 680 | Actor.cs 中同组检查的视觉状态 tag |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 未休眠——正常状态 |
| 1 | 休眠中——占据格位但无法行动/被选中，等待唤醒条件满足 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 207 | 全部 value=1（布尔型关键词）；207 条全部为 isReferenceTag（100%），0 条 isPowerKeywordTag——说明 DORMANT 从不作为卡牌自身关键词，始终通过引用关联获得 |
| KEYWORD_TEXT | 1 | 关键词文本键名 `GLOBAL_KEYWORD_DORMANT`，本地化文本键 `GLOBAL_KEYWORD_DORMANT_TEXT` |
