# FORGETFUL (389)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 11 条记录 (CARD_TAG.json) | `_query_card_tag.py` → 11 cards
> 🔵 客户端可验证

## 机制

FORGETFUL（健忘）是一个标记随从"遗忘"目标/效果的 tag。当随从具有此 tag 时，客户端在两个层面改变其行为：

**视觉层面**：
- `TargetReticleManager` 检测到源实体有此 tag 时，将目标指示器设为 **QuestionMark** 类型（问号图标），视觉上表现为该随从的攻击/效果目标不确定——推测旨在向对手隐藏真实目标选择。
- `Entity.cs` 和 `EntityBase.cs` 在决定法术视觉效果类型时，将 FORGETFUL 与触发类视觉效果（Spellburst、EndOfTurn 等）归为一组，用于选择正确的视觉特效叠加模式。

**值的来源**：dbf 中有 11 条 CARD_TAG 记录，说明部分卡牌在数据层面静态配置了此 tag。推测服务端在特定条件下也会动态设置。

**写入方**：客户端代码中未发现 SetTag 调用。写入推测由服务端控制（dbf 静态配置 + power 脚本动态设置）。

## 代码引用

### TargetReticleManager.cs — `CreateFriendlyTargetArrow()`（行：181）
```csharp
if (GameState.Get().GetGameEntity().HasTag(GAME_TAG.ALL_TARGETS_RANDOM) || sourceEntity.HasTag(GAME_TAG.FORGETFUL) || sourceEntity.HasTag(GAME_TAG.FORGETFUL_ATTACK_VISUAL))
{
    this.m_reticleType = TARGET_RETICLE_TYPE.QuestionMark;
}
```
当创建友方目标箭头时，检查源实体是否带有 FORGETFUL tag。如果带有此 tag，目标指示器类型设为 QuestionMark——使目标的箭头指示显示为问号，向对手隐藏随从的实际攻击/效果目标。`ALL_TARGETS_RANDOM` 和 `FORGETFUL_ATTACK_VISUAL` 是类似效果的平行条件。

### EntityBase.cs — 法术视觉类型选择（行：1364）
```csharp
bool flag2 = this.HasTriggerVisual() || this.HasOverheal() || this.HasEndOfTurnTrigger() || this.HasTag(GAME_TAG.FORGETFUL) || this.HasTag(GAME_TAG.STARSHIP_LAUNCH_TRIGGER);
```
在判断实体应显示哪种法术视觉特效时，FORGETFUL 被归入触发类视觉效果（与 HasTriggerVisual、HasOverheal 等并列）。当同时存在 trigger 效果和 forgetful 标记时，选择叠加型视觉特效。

### Entity.cs — 法术视觉类型选择（行：3621）
```csharp
bool flag2 = base.HasTriggerVisual() || this.DoEnchantmentsHaveTriggerVisuals() || base.HasOverheal() || base.HasEndOfTurnTrigger() || base.HasTag(GAME_TAG.FORGETFUL) || base.HasTag(GAME_TAG.STARSHIP_LAUNCH_TRIGGER);
```
与 EntityBase.cs 中的逻辑类似，额外检查附魔是否包含触发型视觉效果。FORGETFUL 在此处同样作为触发类视觉效果的标志之一。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORGETFUL_ATTACK_VISUAL | 3460 | TargetReticleManager 中同级条件，共同控制问号目标指示器 |
| ALL_TARGETS_RANDOM | 477 | TargetReticleManager 中同级条件，效果相似 |
| STARSHIP_LAUNCH_TRIGGER | 4013 | 法术视觉选择中的同级条件 |
| SPELLBURST | 1427 | 法术视觉选择中的协同效果——FORGETFUL + trigger 触发叠加显示 |

## 值语义

**类型**：布尔（运行时标记，存在即表示随从"遗忘"目标/效果）

| 值 | 含义 |
|----|------|
| 0 | 无 FORGETFUL 状态（默认） |
| 1 | 标记为 FORGETFUL——目标指示器显示为问号 |

## dbf 数据

| 来源 | 记录数 | 备注 |
|------|--------|------|
| CARD_TAG | 11 | 11 张卡牌，值全为 1，全部 `isPowerKeywordTag: 1`，无 isReferenceTag |

静态配置仅覆盖 11 张卡牌，推测大部分 FORGETFUL 状态由服务端在对局中动态写入。
