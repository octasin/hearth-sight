# CANT_MOVE_MINION (1848)

> **Tier 1** 🔵 | `_classify.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

阻止玩家在棋盘上移动该随从。当对局中的游戏实体（game entity）拥有 ALLOW_MOVE_MINION tag 时，玩家可以拖拽移动随从的位置——但拥有 CANT_MOVE_MINION tag 的特定随从被排除在外，无法被移动。

客户端在 InputManager 的鼠标点击处理中读取此 tag：当玩家点击一个随从且全局允许移动时，先检查该随从是否有 CANT_MOVE_MINION——若有则立即返回，不进入移动拖拽流程。此外还有一个前置条件：卡牌的输入功能必须已启用（`card.IsInputEnabled()`），两者任一不满足都阻止移动。

### 值的来源

dbf 无记录——运行时 tag。推测由服务端在对局中根据随从的特定状态或效果设置。写入方未在客户端代码中。

### 生命周期

对局中由服务端写入。客户端在玩家点击随从时读取。对局中可能变化——某些效果可能临时禁止移动某随从。

## 代码引用

### InputManager.cs — 鼠标点击处理（行：3367-3384）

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
    if (this.m_universalInputManager.IsTouchMode())
    {
        if (this.m_mousedOverTimer > this.GetMouseOverDelay(clickedEntity))
        {
            return;
        }
        if (InputCollection.GetMouseButtonUp(0))
        {
```

点击处理逻辑：首先检查全局是否允许移动（ALLOW_MOVE_MINION 对随从，ALLOW_MOVE_BACON_SPELL 对酒馆法术）。若允许，再检查该具体卡牌的移动是否被阻止——条件为输入未启用 或 拥有 CANT_MOVE_MINION tag。两条路径任一满足即提前返回，不执行后续的拖拽移动逻辑。

### GAME_TAG.cs — 枚举定义（行：~3698 附近）

```csharp
CANT_MOVE_MINION = 1848,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| ALLOW_MOVE_MINION | 1356 | 前置条件：全局允许移动随从的开关——需此 tag 存在于 game entity 上，CANT_MOVE_MINION 的检查才有意义 |
| ALLOW_MOVE_BACON_SPELL | 3111 | 并列逻辑：允许移动酒馆法术的全局开关——与 ALLOW_MOVE_MINION 并列，但 CANT_MOVE_MINION 仅作用于随从 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 或不存在 | 不禁止移动——若全局部允许且输入已启用，随从可被拖拽移动 |
| 1 | 禁止移动——即使全局开关允许，该随从也不可被拖拽 |
