# STARSHIP_LAUNCH_TRIGGER (4013)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 7 records (CARD_TAG) | `_query_card_tag.py` → 7 cards
> 可见性：🔵 客户端可验证（HasTag）

## 机制

标记一个实体拥有"星舰发射"（Starship Launch）的触发能力。在 `Entity.GetTriggerSpellType()` 和 `EntityBase.GetTriggerSpellType()` 中，此 tag 与 `FORGETFUL`、`HasOverheal()`、`HasEndOfTurnTrigger()` 等并列作为 `HasTriggerVisual()` 的补充条件——拥有此 tag 的实体将获得触发特效类型。

星舰（Starship）是游戏中的一种随从类型。星舰发射是一个关键时刻（如随从亡语触发、玩家主动发射），此 tag 让客户端知道该实体有星舰发射触发，从而在 UI 层面展示正确的触发视觉特效（光环、闪电等）。

7 张卡牌在 dbf 中配置了此 tag，tagValue 均为 1。

值的来源：卡牌数据静态配置（CARD_TAG）。

### 生命周期

实体创建时从 dbf 加载。对局中通常不变。

## 代码引用

### Entity.cs — `GetTriggerSpellType()`（行：3621）

```csharp
bool flag2 = base.HasTriggerVisual() || this.DoEnchantmentsHaveTriggerVisuals() || 
	base.HasOverheal() || base.HasEndOfTurnTrigger() || 
	base.HasTag(GAME_TAG.FORGETFUL) || base.HasTag(GAME_TAG.STARSHIP_LAUNCH_TRIGGER);
```

在 Entity 的触发特效判定中，此 tag 与多个触发条件并列，共同决定实体是否显示触发视觉特效。

### EntityBase.cs — `GetTriggerSpellType()`（行：1364）

```csharp
bool flag2 = this.HasTriggerVisual() || this.HasOverheal() || 
	this.HasEndOfTurnTrigger() || this.HasTag(GAME_TAG.FORGETFUL) || 
	this.HasTag(GAME_TAG.STARSHIP_LAUNCH_TRIGGER);
```

EntityBase 中相同的判定逻辑（不含附魔检查版本）。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORGETFUL | - | 同条件组的其他触发类型标志 |
| IS_RELAUNCHED_STARSHIP | 4030 | 关联——标记星舰是否为重新发射（影响动画延迟） |

## 值语义

**类型**：布尔（存在性检测——HasTag）

| 值 | 含义 |
|----|------|
| 1（存在） | 实体有星舰发射触发，显示对应触发视觉特效 |
| 不存在 | 无此触发类型 |

dbf 记录：7 张卡牌，tagValue 均为 1。
