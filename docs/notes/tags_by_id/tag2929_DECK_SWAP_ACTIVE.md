# DECK_SWAP_ACTIVE (2929)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🟡 部分可见（仅有 enum_only 引用）

## 机制

DECK_SWAP_ACTIVE 是一个客户端视觉标记，在 `GameEntity.OnTagChanged()` 中消费。当 tag 值在 0 与非 0 之间变化时（`change.oldValue == 0 || change.newValue == 0`），触发 `Board.Get().PlayDeckSwapSpell()` 播放卡组交换特效。如果两边都不为 0 则跳过，不播放特效。

从名称和代码模式推断，此 tag 标记当前是否有活跃的卡组交换效果（推测值类型为布尔——0 表示无交换，非 0 表示有交换正在进行或已生效）。客户端仅检查 0 边界过渡，非 0 的具体值含义未知（代码中无进一步的 switch/if 分派）。写入方由服务端控制，具体触发场景（哪些卡牌效果或游戏事件会导致卡组交换）客户端不可得。

## 代码引用

### GameEntity.cs — `OnTagChanged()`（行：740-759）

```csharp
else if (tag != GAME_TAG.DECK_SWAP_ACTIVE)
{
    if (tag == GAME_TAG.BACON_COMBAT_DAMAGE_CAP_ENABLED)
    {
        PlayerLeaderboardManager.Get().UpdateDamageCap();
        return;
    }
    if (tag != GAME_TAG.BACON_ALT_TAVERN_IN_PROGRESS)
    {
        return;
    }
}
else
{
    if (change.oldValue == 0 || change.newValue == 0)
    {
        Board.Get().PlayDeckSwapSpell();
        return;
    }
    return;
}
```

此段位于 `GameEntity.OnTagChanged()` 中，通过 `tag != GAME_TAG.DECK_SWAP_ACTIVE` 做分支分流。当 tag 为 DECK_SWAP_ACTIVE 时走 `else` 分支，检查值是否跨越 0 边界，若是则播放卡组交换视觉特效。

### GAME_TAG.cs — 枚举定义（行：169）

```csharp
DECK_SWAP_ACTIVE = 2929,
```

## 值语义

**类型**：推测为布尔

| 值 | 含义 |
|----|------|
| 0 | 无活跃的卡组交换（推测） |
| 非 0 | 卡组交换活跃中（推测） |

值语义来自代码中 `oldValue == 0 || newValue == 0` 的检查模式——这是一个典型的 0/非0 边界过渡检测。dbf 无记录，值完全由运行时控制。

## dbf 数据

dbf 无记录——纯运行时 tag。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BOARD_VISUAL_STATE | 1347 | 同一 `OnTagChanged()` 方法中相邻分支，均为棋盘点视觉状态变化 |
| BACON_CHOSEN_BOARD_SKIN_ID | 2264 | 同一 `OnTagChanged()` 方法中相邻分支 |
| BACON_COMBAT_DAMAGE_CAP_ENABLED | 3403 | 同一 `else if` 链中的相邻 tag |
| BACON_ALT_TAVERN_IN_PROGRESS | 4451 | 同一 `else if` 链中的相邻 tag |
