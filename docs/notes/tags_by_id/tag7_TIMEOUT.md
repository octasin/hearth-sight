# TIMEOUT (7)

> **Tier 1** 🔵 客户端可验证 | `_query_tag_index.py` -> in_index: true, ref_types: [GetTag, HasTag], 1 files, 2 call sites | `_query_dbf_tag.py` -> 0 records | `_query_card_tag.py` -> 0 cards | depth: standard

## 机制

TIMEOUT 是玩家实体上的 tag，值为秒数，控制该玩家的倒计时超时时长。客户端在 TurnTimer 组件更新倒计时时，从当前玩家的该 tag 读取值，将其作为倒计时的超时上限（m_countdownTimeoutSec）。

该值通常由服务端在每次回合开始时写入——服务端根据游戏模式（标准/酒馆战棋/冒险等）和回合数决定每个玩家的超时秒数。客户端只读取，不写入。

dbf 无记录——此 tag 为纯运行时 tag，不在任何卡牌的静态数据中定义。

## 代码引用

### TurnTimer.cs -- UpdateCountdownTimeout（行 405-423）

```csharp
private void UpdateCountdownTimeout()
{
    this.m_countdownTimeoutSec = 0f;
    if (GameState.Get() == null)
    {
        return;
    }
    Player currentPlayer = GameState.Get().GetCurrentPlayer();
    if (currentPlayer == null)
    {
        return;
    }
    if (!currentPlayer.HasTag(GAME_TAG.TIMEOUT))
    {
        return;
    }
    int tag = currentPlayer.GetTag(GAME_TAG.TIMEOUT);
    this.m_countdownTimeoutSec = (float)tag;
}
```

消费代码：先通过 HasTag 检查当前玩家是否有 TIMEOUT tag，有则通过 GetTag 读取值，转换为浮点数后赋给 `m_countdownTimeoutSec` 作为倒计时超时上限。若玩家无此 tag，`m_countdownTimeoutSec` 保持为 0（即无超时限制）。

## 值语义

| 值 | 含义 |
|----|------|
| 正整数值 | 该玩家的回合倒计时秒数上限 |
| 无此 tag | 无超时限制（`m_countdownTimeoutSec` 为 0） |

类型：数值型。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| PLAYSTATE | 17 | 与回合流程相关的玩家状态 tag，同属 GameState.OnTagChanged 的预处理分支 |
| TURN | 20 | 回合数，决定每回合的超时时长 |
| CURRENT_PLAYER | 23 | 标记当前行动玩家，TurnTimer 从当前玩家读取 TIMEOUT 值 |

## dbf 数据

无 dbf 记录——纯运行时 tag，由服务端写入。
