# IS_USING_PASS_OPTION (3185)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 标记当前实体**正在使用传递（Pass）操作**——即 Battlegrounds Duos 模式中，玩家正在将一张卡牌传递给队友的过程中。它是"传递"操作的运行时状态标记，区别于 `BACON_DUO_PASSABLE`（3178）——后者表示"可以传递"，此 tag 表示"正在传递中"（从名称和使用上下文推断）。

客户端的消费分布在三个场景：

1. **手牌 spell 保护**（`Card.ShouldDeactivateHandSpellsWhenTransitioningToNullZone()`）：当卡牌持有此 tag 时，在 zone 切换（离开手牌）时不解除手牌 spell。这确保了传递动画期间手牌的视觉状态不被清除。
2. **portal 特效选择**（`Card.GetBestNullZoneSpell()`）：当卡牌持有此 tag 时，优先使用 `ENTER_PORTAL` spell 作为离场特效——即展示传送门动画，暗示卡牌"传送"到了队友手中。
3. **play 特效排除**（`PowerSpellController.GetOrCreateEffect()`）：当卡牌持有此 tag 时，跳过默认的 play 效果——传递不是"打出"，不应触发战斗/法术特效。此 tag 与 `IS_USING_TRADE_OPTION`、`IS_USING_FORGE_OPTION` 并列检查。

tag 的写入方（由谁设置、何时设置）在客户端代码中不可见。

### 值的来源

值由服务端设置——推测在玩家确认传递操作、卡牌动画开始前写入。dbf 中无静态配置记录——纯运行时 tag。

### 生命周期

推测在传递操作开始时设置、传递完成（卡牌到达队友手牌）后清除。具体生命周期在客户端代码中不可见。

## 代码引用

### Card.cs — `ShouldDeactivateHandSpellsWhenTransitioningToNullZone()`（行：5909-5912）

```csharp
public bool ShouldDeactivateHandSpellsWhenTransitioningToNullZone()
{
    return this.m_entity == null || !this.m_entity.HasTag(GAME_TAG.IS_USING_PASS_OPTION);
}
```

当 entity 持有此 tag 时，方法返回 false——不解除手牌 spell。这保护了传递动画期间的手牌视觉状态。

### Card.cs — `GetBestNullZoneSpell()`（行：10505-10519）

```csharp
private Spell GetBestNullZoneSpell()
{
    if (this.m_entity.HasTag(GAME_TAG.IS_USING_PASS_OPTION))
    {
        return this.m_actor.GetSpell(SpellType.ENTER_PORTAL);
    }
    if (this.m_entity.HasTag(GAME_TAG.GHOSTLY) && this.GetControllerSide() == global::Player.Side.FRIENDLY && this.m_prevZone is ZoneHand && this.m_actor != null)
    {
        return this.m_actor.GetSpell(SpellType.GHOSTLY_DEATH);
    }
    if (this.m_entity.IsSpell() && this.m_prevZone is ZoneHand && this.m_actor != null && this.m_zone is ZoneGraveyard)
    {
        return this.m_actor.GetSpell(SpellType.POWER_UP);
    }
    return null;
}
```

此 tag 的检查优先级最高——优先于 GHOSTLY 和 spell 的离场特效。传递操作使用 `ENTER_PORTAL`（传送门）spell 作为视觉反馈。

### PowerSpellController.cs — `GetOrCreateEffect()`（行：218-298，相关行 294）

```csharp
public static CardEffect GetOrCreateEffect(Card card, PowerTaskList taskList)
{
    // ... 处理 subOption、additional play effect 等 ...
    if (subOption >= 0)
    {
        result = card.GetSubOptionEffect(subOption, num);
    }
    else if (!entity.HasTag(GAME_TAG.IS_USING_TRADE_OPTION) && !entity.HasTag(GAME_TAG.IS_USING_FORGE_OPTION) && !entity.HasTag(GAME_TAG.IS_USING_PASS_OPTION))
    {
        result = card.GetPlayEffect(num);
    }
    return result;
}
```

当 entity 持有三个"正在使用 X 操作"tag 中的任意一个时，跳过默认 play effect。这防止传递操作错误触发卡牌的打出特效。

### GAME_TAG.cs — 枚举定义（行：1639）

```csharp
IS_USING_PASS_OPTION = 3185,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_DUO_PASSABLE | 3178 | Pass 操作的"可传递"标记——B.PASSABLE 表示可以传，IS_USING_PASS_OPTION 表示正在传 |
| IS_USING_TRADE_OPTION | 2045 | 同组 tag——正在交易的运行时标记，`GetOrCreateEffect()` 中并列检查 |
| IS_USING_FORGE_OPTION | 2869 | 同组 tag——正在锻造的运行时标记，`GetOrCreateEffect()` 中并列检查 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 当前不在使用传递操作 |
| 1 | 正在使用传递操作（动画/特效播放中） |
