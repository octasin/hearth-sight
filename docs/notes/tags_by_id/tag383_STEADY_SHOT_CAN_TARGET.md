# STEADY_SHOT_CAN_TARGET (383)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

STEADY_SHOT_CAN_TARGET 是一个纯运行时 tag，控制猎人英雄技能"稳固射击"（Steady Shot）的可指向目标视觉特效。当猎人玩家持有可指向目标的英雄技能（如通过特定卡牌效果升级后的英雄技能可以指定目标而非必定打脸），服务端将此 tag 设置在玩家实体上。

客户端在两处使用此 tag：
- `Card.cs`：在英雄技能卡牌的视觉效果初始化时，检查玩家的控制器是否拥有此 tag 且英雄技能属于猎人职业。若是，激活 `STEADY_SHOT_CAN_TARGET` 法术特效（通常在英雄技能卡牌周围显示可交互的视觉光环）。
- `Player.cs`：在 `HandleTagChange` 中监听此 tag 的变化，当 tag 值变更时在英雄技能卡牌上切换法术特效的显示/隐藏。

**值的来源**：运行时由服务端写入（dbf 无记录）。触发条件推测为猎人英雄技能变为可指向目标版本的时机（如特定卡牌效果或英雄升级）。

**写入方**：客户端代码中未发现 SetTag 调用。写入由服务端控制。

## 代码引用

### Card.cs — 英雄技能 actor 更新逻辑（行：3811-3813）
```csharp
if (controller.HasTag(GAME_TAG.STEADY_SHOT_CAN_TARGET) && this.m_entity.HasClass(TAG_CLASS.HUNTER))
{
    this.m_actor.ActivateSpellBirthState(SpellType.STEADY_SHOT_CAN_TARGET);
}
```
在英雄技能卡牌的 actor 初始化/更新逻辑中，检查两个条件：玩家的控制器实体拥有此 tag，且当前实体属于猎人职业。满足条件时激活对应的法术视觉特效。

### Player.cs — `HandleTagChange()`（行：1155-1159）
```csharp
if (tag == GAME_TAG.STEADY_SHOT_CAN_TARGET)
{
    Card heroPowerCard = this.GetHeroPowerCard();
    this.ToggleActorSpellOnCard(heroPowerCard, change, SpellType.STEADY_SHOT_CAN_TARGET);
    return;
}
```
当此 tag 在玩家实体上发生变化时，获取玩家的英雄技能卡牌并切换法术特效的开关状态。`ToggleActorSpellOnCard` 根据 tag 的 oldValue/newValue 决定显示或隐藏视觉特效。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| HERO_POWER | 380 | 特效应用的目标卡牌——英雄技能卡 |
| TAG_CLASS.HUNTER | (TAG_CLASS enum 3) | 条件判断中的职业检查，限定特效仅对猎人生效 |

## 值语义

**类型**：布尔（运行时标记，存在即表示英雄技能可指向目标）

dbf 无记录，值完全由服务端运行时控制。确切的值域和写入时机无法从客户端代码获得。
