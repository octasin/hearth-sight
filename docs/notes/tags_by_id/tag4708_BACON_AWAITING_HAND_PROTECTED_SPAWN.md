# BACON_AWAITING_HAND_PROTECTED_SPAWN (4708)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> 🟡 部分可见（仅 enum_only 引用）| `_query_dbf_tag.py` → 0 条记录 | `_query_card_tag.py` → 0 cards

## 机制

BACON_AWAITING_HAND_PROTECTED_SPAWN 是一个酒馆战棋卡牌隐藏控制 tag。当此 tag 的值变为大于 0（即 `change.newValue > 0`）时，客户端调用 `HideCard()` 将卡牌隐藏。推测用于酒馆战棋中等待手牌保护生成（protected spawn）期间的卡牌显示控制 -- 在某些游戏状态下（如等待随从生成），卡牌需要暂时隐藏。

此 tag 是 enum_only 引用 -- 仅在 `tag == GAME_TAG.BACON_AWAITING_HAND_PROTECTED_SPAWN` 的比较中出现，无 HasTag/GetTag 调用（但在 OnTagChanged 回调的链式比较中检查 tag 标识）；其值通过 `change.newValue` 被读取。卡牌何时被设为隐藏、何时恢复显示，由服务端控制，客户端仅响应 tag 值变化。

## 代码引用

### Card.cs -- OnTagChanged 回调（行：3505-3523）
```csharp
else if (tag != GAME_TAG.DISPLAY_ENTITY_ON_MOUSEOVER)
{
    if (tag != GAME_TAG.BACON_AWAITING_HAND_PROTECTED_SPAWN)
    {
        if (tag != GAME_TAG.RACE_ALSO_UPDATE_COUNT)
        {
            goto IL_A24;
        }
        goto IL_7C9;
    }
    else
    {
        if (change.newValue > 0)
        {
            this.HideCard();
            goto IL_A24;
        }
        goto IL_A24;
    }
}
```
在 OnTagChanged 回调中，当 tag 为 BACON_AWAITING_HAND_PROTECTED_SPAWN 且新值大于 0 时，调用 `this.HideCard()` 将卡牌隐藏。这是 enum_only 消费模式 -- 通过链式比较 tag 标识，然后读取 change.newValue 判断行为。

### GAME_TAG.cs -- 枚举定义（行：739）
```csharp
BACON_AWAITING_HAND_PROTECTED_SPAWN = 4708,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| RACE_ALSO_UPDATE_COUNT | (关联) | 同 OnTagChanged 链中的相邻判断 |
| DISPLAY_ENTITY_ON_MOUSEOVER | (关联) | 同 OnTagChanged 链中的前置判断 |

## 值语义

**类型**：数值（> 0 触发隐藏）

| 值 | 含义 |
|----|------|
| > 0 | 触发卡牌隐藏 -- 调用 `HideCard()` |
| ≤ 0 或无 tag | 不执行隐藏逻辑 |

来源：`_query_card_tag.py` 返回 0 条 CARD_TAG 记录 -- 此 tag 为纯运行时 tag，值由服务端通过 OnTagChanged 推送。
