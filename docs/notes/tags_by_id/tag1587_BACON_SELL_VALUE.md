# BACON_SELL_VALUE (1587)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 6 records (CARD_TAG) | `_query_card_tag.py` → 6 cards
> 🔵 客户端可验证

## 机制

此 tag 记录酒馆战棋随从的出售价格（卖出可获得的金币数）。客户端在 `GameState.SetCustomMoveMinionTargetSpellVariables()` 中读取该 tag 的值——该方法在玩家拖拽随从到出售区时，通过 PlayMakerFSM（Unity 可视化状态机，控制目标选择卡牌的 UI 变量）设置 `SellPrice` 字符串变量，驱动出售价格显示。若 tag 值为 0（未设置），默认回退为 1（标准出售价格 1 金币）。

写入方未在客户端代码中暴露，推测由 dbf 静态配置（6 条 CARD_TAG 记录，值分别为 1、3、6）或服务端设置。dbf 中值 3 和 6 暗示某些特殊随从有更高的出售价格。

## 代码引用

### GameState.cs — `SetCustomMoveMinionTargetSpellVariables()`（行：3936-3948）

```csharp
private void SetCustomMoveMinionTargetSpellVariables(PlayMakerFSM hoverTargetCardDefPlaymaker, global::Entity movedEntity)
{
    if (hoverTargetCardDefPlaymaker.Fsm.GetFsmString("SellPrice") == null)
    {
        return;
    }
    int num = movedEntity.GetTag(GAME_TAG.BACON_SELL_VALUE);
    if (num == 0)
    {
        num = 1;
    }
    hoverTargetCardDefPlaymaker.Fsm.GetFsmString("SellPrice").Value = num.ToString();
}
```

读取 movedEntity 的 tag 值作为售价。tag 为 0 时默认取 1（常规售价），然后写入 PlayMakerFSM 的 `SellPrice` 变量供 UI 使用。

### GAME_TAG.cs — 枚举定义（行：1833）

```csharp
BACON_SELL_VALUE = 1587,
```

## 关联 tag

无明确关联 tag——此 tag 在售价显示逻辑中独立使用。

## 值语义

**类型**：数值（金币数）

| 值 | 含义 |
|----|------|
| 0 | 未设置，按默认售价 1 金币处理 |
| N（>0） | 出售可获得 N 金币 |

**dbf**：6 条 CARD_TAG 记录。值分布：1（4 张）、3（1 张）、6（1 张）。暗示不同随从可因特殊效果而有更高售价（如金色版本或特殊随从）。
