> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

# AI_MAKES_DECISIONS_FOR_PLAYER (1335)

## 机制

这是一个运行时 tag，标记某个玩家的决策由 AI 代劳。当玩家（Player 实体）上设置此 tag 后，客户端的输入管理器会拒绝该玩家的手动操作。

客户端唯一的消费点在 `InputManager.PermitDecisionMakingInput()` 中：该方法检查己方玩家（FriendlySidePlayer）是否设置了此 tag，如果有则返回 `false`，禁止玩家进行任何决策输入。

从名称和使用场景推断，此 tag 用于以下情况：
- **AI 接管**：当玩家断开连接或挂机时，服务端设置此 tag 让 AI 代理该玩家的决策
- **调试/测试**：开发模式下让 AI 代替玩家操作以测试游戏流程

### 值的来源

值的来源和写入方未在客户端代码中——客户端仅读取（HasTag）。推测由服务端在对局中动态设置到 Player 实体上。dbf 中无此 tag 的记录（纯运行时 tag）。

### 生命周期

推测由服务端根据对局状态动态设置（如玩家断线时设为 1，重连后清除）。客户端未发现 SetTag 写入调用，写入方由服务端控制。

## 代码引用

### InputManager.cs — `PermitDecisionMakingInput()`（行：534）
```csharp
public bool PermitDecisionMakingInput()
{
    GameMgr gameMgr = GameMgr.Get();
    if (gameMgr != null && gameMgr.IsSpectator())
    {
        return false;
    }
    if (this.m_gameState != null)
    {
        Player friendlySidePlayer = this.m_gameState.GetFriendlySidePlayer();
        if (friendlySidePlayer != null && friendlySidePlayer.HasTag(GAME_TAG.AI_MAKES_DECISIONS_FOR_PLAYER))
        {
            return false;
        }
    }
    return true;
}
```
当己方玩家的 AI_MAKES_DECISIONS_FOR_PLAYER tag 被设置时，输入管理器拒绝所有决策输入（`return false`）。此方法在观众模式下也返回 false——两种情况下玩家都无法操作。

## 关联 tag

无明确关联 tag。此 tag 独立运作，在客户端代码中未与其他 tag 联动。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 玩家自行决策（正常模式） |
| 1 | AI 代替此玩家做决策 |

值语义基于代码行为推断——代码仅做 HasTag 检查（存在性检查），因此 tag 表现为布尔语义。
