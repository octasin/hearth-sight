# FORCE_GREEN_GLOW_ACTIVE (1693)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（HasTag）

## 机制

此 tag 在佣兵战棋（Lettuce/Mercenaries）模式中，强制实体显示为"可打出"的绿色高亮状态（green glow），无论其实际的出牌条件是否满足。它是一个布尔值 tag，作用于实体级别。

在卡牌的可打出状态判断逻辑中（`Card.DeterminePlayState()`），如果实体有此 tag 且受己方控制（`IsControlledByFriendlySidePlayer()`），则卡牌 Actor 直接被设置为 PLAYABLE 状态——鼠标悬浮时显示 `CARD_PLAYABLE_MOUSE_OVER`，否则显示 `CARD_PLAYABLE`。此分支位于常规出牌条件检查的末尾，且通过 `return true` 直接返回，因此覆盖了前面的条件判断逻辑。

此 tag 的代码消费环境明确在佣兵战棋模式中：同一条件分支内调用了 `ShouldHighlightSelectedLettuceCharacter(state)`，说明此 tag 主要用于佣兵角色的出牌高亮控制。从名称推断（"FORCE"），此 tag 的目的可能是强制让特定佣兵技能在视觉上表现为可打出，即使法力费用等其他条件未满足。

写入方未在客户端代码中找到——index 仅返回 HasTag 调用点，无 SetTag 引用。推测此 tag 由服务端在佣兵对局中运行时设置。dbf 中无任何记录——这是一个纯运行时 tag。

## 代码引用

### Card.cs — `DeterminePlayState()`（行：5405）

```csharp
if (this.m_entity.HasTag(GAME_TAG.FORCE_GREEN_GLOW_ACTIVE) && this.m_entity.IsControlledByFriendlySidePlayer())
{
    bool flag2 = this.m_mousedOver || this.ShouldHighlightSelectedLettuceCharacter(state);
    this.m_actor.SetActorState(flag2 ? ActorStateType.CARD_PLAYABLE_MOUSE_OVER : ActorStateType.CARD_PLAYABLE);
    return true;
}
if (GameState.Get().GetGameEntity().ShouldSuppressOptionHighlight(this.m_entity))
{
    return false;
}
```

HasTag 检查 + 己方控制检查后，根据鼠标悬浮状态和佣兵角色选中状态设置不同的 Actor 状态。两个条件同时满足才生效：有此 tag 且是己方实体。此代码位于常规出牌条件检查之后，通过 `return true` 覆盖前面的判断。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| 无明确关联 tag | — | 此 tag 独立工作，未在代码引用中与其他 tag 形成直接联动。代码中的 `ShouldSuppressOptionHighlight` 紧随其后，但两者是独立的排他性判断而非联动关系 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0（无此 tag） | 卡牌的可打出高亮由默认逻辑决定 |
| 1（有此 tag） | 强制卡牌显示为绿色可打出高亮（需己方控制且用于佣兵战棋模式） |

dbf 无记录。此 tag 为纯运行时标记，推测值由服务端在佣兵对局中动态设置。
