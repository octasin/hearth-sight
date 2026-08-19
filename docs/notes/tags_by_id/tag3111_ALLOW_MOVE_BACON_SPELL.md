# ALLOW_MOVE_BACON_SPELL (3111)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

ALLOW_MOVE_BACON_SPELL 标记一场酒馆战棋对局中是否允许玩家移动酒馆法术（Bacon Spell）牌。该 tag 标注在 GameEntity（对局实体）上，作为全局开关。

消费场景：

**Card 的交互状态**（行 5451）：在 `Card.DetermineActorStateForZone()` 中，判断卡牌是否可移动——检查 GameEntity 是否有 `ALLOW_MOVE_BACON_SPELL` tag 且 entity 是否是酒馆法术。如果条件满足，法术牌在手牌中会显示为可移动状态。

**InputManager 的点击处理**（行 3367）：处理对手卡牌被点击时的行为——如果 GameEntity 有 `ALLOW_MOVE_BACON_SPELL` 且被点击的 entity 是酒馆法术，则启用移动操作（类似 `ALLOW_MOVE_MINION` 对随从的作用）。此检查前还有 `CANT_MOVE_MINION` 和 pending choice target 等额外限制。

`ALLOW_MOVE_BACON_SPELL` 和 `ALLOW_MOVE_MINION` 构成对称的对局规则标记——前者控制法术牌的移动权限，后者控制随从牌的移动权限。

dbf 中无记录——该 tag 由服务端在对局创建时根据游戏规则设置在 GameEntity 上。

### 值的来源

推测由服务端在对局创建时设置在 GameEntity 上。客户端通过 HasTag 消费。

### 生命周期

对局开始时设置，在整个对局中作为全局开关存在。Card 和 InputManager 在交互判断时读取。值在对局中不变。

## 代码引用

### Card.cs — 卡牌可移动状态判断（行：5450-5452）

```csharp
bool flag6 = state.GetGameEntity().HasTag(GAME_TAG.ALLOW_MOVE_MINION) && this.m_entity.IsMinion();
bool flag7 = state.GetGameEntity().HasTag(GAME_TAG.ALLOW_MOVE_BACON_SPELL) && this.m_entity.IsBaconSpell();
if (!flag3 || (!flag6 && !flag7))
```

消费代码：对称结构——flag6 检查 ALLOW_MOVE_MINION × IsMinion（随从可移动），flag7 检查 ALLOW_MOVE_BACON_SPELL × IsBaconSpell（法术可移动）。两者逻辑完全对称。

### InputManager.cs — 对手卡牌点击处理（行：3367-3373）

```csharp
if ((gameEntity.HasTag(GAME_TAG.ALLOW_MOVE_MINION) && clickedEntity.IsMinion()) || (gameEntity.HasTag(GAME_TAG.ALLOW_MOVE_BACON_SPELL) && clickedEntity.IsBaconSpell()))
{
    if ((card != null && !card.IsInputEnabled()) || clickedEntity.HasTag(GAME_TAG.CANT_MOVE_MINION))
    {
        return;
    }
    if (this.HasPendingChoiceTarget())
    {
        return;
    }
```

消费代码：并行的 OR 条件——ALLOW_MOVE_MINION × 随从 或 ALLOW_MOVE_BACON_SPELL × 法术。被阻止的条件：card 输入禁用、有 CANT_MOVE_MINION tag、有 pending choice target。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ALLOW_MOVE_MINION | 1356 | 对称标记——控制随从移动权限。与 ALLOW_MOVE_BACON_SPELL 在 Card.cs 和 InputManager.cs 中并列使用 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 允许移动酒馆法术牌（手牌中显示可移动状态） |
| 0 / 无此 tag | 禁止移动酒馆法术牌 |
