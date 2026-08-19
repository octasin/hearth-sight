# REVEAL_CHOICES (792)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 file, 2 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

REVEAL_CHOICES 是 game entity 上的一个标记 tag，控制对手的鼠标悬停行为是否向本地玩家"揭示"手牌选择。当此 tag 存在时，RemoteActionHandler 在处理对手鼠标悬停事件时会跳过通知逻辑——即不向对手发送悬停通知（NotifyOpponentMousedOverThisCard / NotifyOpponentMousedOffThisCard），也不向队友发送悬停通知（NotifyTeammateMousedOverThisCard / NotifyTeammateMousedOffThisCard）。

从名称推断：此 tag 用于某些游戏模式（如冒险模式特定阶段、教学关卡等），在这些模式中玩家的手牌选择应该对对手可见或不需要隐藏，因此不需要追踪对手的鼠标悬停来隐藏信息。

### 值的来源

纯运行时 tag，推测由服务端在特定游戏模式中设置。dbf 无记录。

### 生命周期

- **写入**：推测服务端在需要"公开手牌选择"的模式中设置
- **读取**：RemoteActionHandler 在处理对手/队友鼠标悬停时检查
- **对局中变化**：推测固定——在相应模式中持续存在，不频繁切换

## 代码引用

### RemoteActionHandler.cs — 对手鼠标悬停通知抑制（行：355, 373）

```csharp
// 对手端：
if (!GameState.Get().GetGameEntity().HasTag(GAME_TAG.REVEAL_CHOICES))
{
    if (card != null)
    {
        card.NotifyOpponentMousedOffThisCard();
    }
    if (card2 != null)
    {
        card2.NotifyOpponentMousedOverThisCard();
    }
}

// 队友端：
if (!GameState.Get().GetGameEntity().HasTag(GAME_TAG.REVEAL_CHOICES))
{
    if (card3 != null)
    {
        card3.NotifyTeammateMousedOffThisCard();
    }
    if (card4 != null)
    {
        card4.NotifyTeammateMousedOverThisCard();
    }
}
```

**消费方式**：HasTag 存在性检查。当 game entity 有此 tag 时，跳过对手和队友的鼠标悬停通知。此代码位于 `RemoteActionHandler.UpdateWantedTargets()` 方法中（行 ~349-380），该方法处理远程玩家（对手/队友）的 UI 鼠标悬停状态同步。正常模式下，对手鼠标悬停你的手牌时你应该收到通知（可能用于某些 UI 反应）；REVEAL_CHOICES 存在时此机制被抑制。

## 关联 tag

无明确关联 tag。此 tag 的消费代码独立，不与特定 tag 交互——仅通过 HasTag 做存在性检查。

## 值语义

**类型**：布尔型标记

| 值 | 含义 |
|----|------|
| 0（无 tag） | 默认——对手/队友鼠标悬停事件正常通知 |
| 1（有 tag） | 揭示选择——抑制对手/队友鼠标悬停通知 |

dbf 无记录——纯运行时 tag。
