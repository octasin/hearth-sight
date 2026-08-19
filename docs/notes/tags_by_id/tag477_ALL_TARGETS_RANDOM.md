# ALL_TARGETS_RANDOM (477)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 4 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

ALL_TARGETS_RANDOM 是一个 GameEntity 级别的布尔 tag，表示当前对局中所有目标选择变为随机。当此 tag 被设为 1 时，客户端的两个子系统会改变行为：

1. **表情系统 (EmoteHandler)**：在 ALL_TARGETS_RANDOM 对局中，点击表情不再发送指定表情，而是从可用表情列表中随机选择一个发送。同时对手表情可用性检查也会将隐藏表情纳入考虑范围。
2. **目标箭头系统 (TargetReticleManager)**：在 ALL_TARGETS_RANDOM 对局中，友方和敌方目标箭头都显示为问号（`TARGET_RETICLE_TYPE.QuestionMark`），而非默认箭头，视觉上提示玩家目标不可控。

dbf 无记录，此 tag 为纯运行时 tag。写入方未在客户端代码中，推测由服务端设置。具体触发模式（乱斗/冒险/特定对局规则）客户端代码中未暴露。

### 值的来源

运行时由服务端设置，客户端仅读取。客户端无 SetTag 调用。

### 生命周期

客户端在每帧/每次交互时读取——无缓存，每次使用前通过 `GameState.Get().GetGameEntity().HasTag(GAME_TAG.ALL_TARGETS_RANDOM)` 实时查询。客户端仅读取、无 SetTag 调用；推测对局中不会变化，但服务端行为客户端不可得。

## 代码引用

### EmoteHandler.cs — 表情点击处理（行：320）
```csharp
if (!GameState.Get().GetGameEntity().HasTag(GAME_TAG.ALL_TARGETS_RANDOM))
{
    this.m_mousedOverEmote.DoClick();
    return;
}
List<EmoteOption> list = new List<EmoteOption>();
foreach (EmoteOption emoteOption in this.m_availableEmotes.Concat(this.m_HiddenEmotes))
{
    if (emoteOption.CanPlayerUseEmoteType(GameState.Get().GetFriendlySidePlayer()))
    {
        list.Add(emoteOption);
    }
}
if (list.Count > 0)
{
```
当 ALL_TARGETS_RANDOM 未设置时，直接发送点击的表情。当设置时，收集所有可用表情（含隐藏表情），随后随机选择一个发送。

### EmoteHandler.cs — 对手表情可用性检查（行：426）
```csharp
if (GameState.Get().GetGameEntity().HasTag(GAME_TAG.ALL_TARGETS_RANDOM))
{
    using (List<EmoteOption>.Enumerator enumerator = this.m_HiddenEmotes.GetEnumerator())
    {
        while (enumerator.MoveNext())
        {
            if (enumerator.Current.HasEmoteTypeForPlayer(emoteType, opposingSidePlayer))
            {
                return true;
            }
        }
    }
}
```
当 ALL_TARGETS_RANDOM 设置时，检查对手隐藏表情中是否包含指定类型，扩大了表情可用性判定范围。

### TargetReticleManager.cs — `CreateFriendlyTargetArrow()`（行：181）
```csharp
if (GameState.Get().GetGameEntity().HasTag(GAME_TAG.ALL_TARGETS_RANDOM) || sourceEntity.HasTag(GAME_TAG.FORGETFUL) || sourceEntity.HasTag(GAME_TAG.FORGETFUL_ATTACK_VISUAL))
{
    this.m_reticleType = TARGET_RETICLE_TYPE.QuestionMark;
}
else if (sourceEntity.HasTag(GAME_TAG.TARGETING_ARROW_TYPE) && !isAttackArrow)
{
    this.m_reticleType = (TARGET_RETICLE_TYPE)sourceEntity.GetTag(GAME_TAG.TARGETING_ARROW_TYPE);
}
else
{
    Spell playSpell = sourceEntity.GetCard().GetPlaySpell(0, true);
    if (playSpell != null)
    {
        this.m_reticleType = playSpell.m_TargetReticle;
    }
    else
    {
        this.m_reticleType = TARGET_RETICLE_TYPE.DefaultArrow;
    }
}
```
创建友方目标箭头时，ALL_TARGETS_RANDOM 优先级最高——满足即设问号。未设置时依次回退到 TARGETING_ARROW_TYPE 自定义箭头或卡牌 Spell 的默认箭头。

### TargetReticleManager.cs — 敌方目标箭头创建（行：259）
```csharp
if (GameState.Get().GetGameEntity().HasTag(GAME_TAG.ALL_TARGETS_RANDOM))
{
    this.m_reticleType = TARGET_RETICLE_TYPE.QuestionMark;
}
else
{
    this.m_reticleType = TARGET_RETICLE_TYPE.DefaultArrow;
}
```
创建敌方目标箭头时，ALL_TARGETS_RANDOM 设置时显示问号，否则显示默认箭头。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORGETFUL | 1838 | 同一条件分支（TargetReticleManager 行 181），效果类似——目标箭头变问号 |
| FORGETFUL_ATTACK_VISUAL | 3422 | 同一条件分支（TargetReticleManager 行 181），攻击动画时目标箭头变问号 |
| TARGETING_ARROW_TYPE | 1327 | 在 ALL_TARGETS_RANDOM 未设置时被检查，决定自定义箭头类型 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 / 未设置 | 正常目标选择，表情和箭头行为正常 |
| 1 | 所有目标随机，箭头显示问号，表情随机选择 |

从客户端代码只能确认 0 和 1 两种状态，未发现其他值的使用。
