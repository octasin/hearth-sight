# LETTUCE_IS_COMBAT_ACTION_TAKEN (1668)

> **Tier 1** 🟡 部分可见 | `_query_tag_index.py` → in_index: true, ref_types: [enum_only], 1 file, 1 call site
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards

## 机制

此 tag 是佣兵战纪（Lettuce/Mercenaries）模式中标记"战斗动作已执行"的状态。当 tag 值变化时，客户端通过 Card 的 OnTagChanged 处理链触发 `LettuceMissionEntity.UpdateAllMercenaryAbilityOrderBubbleText(false)`——更新所有佣兵技能排序的气泡文本。

此 tag 的消费代码是 UI 响应：战斗中某个佣兵执行动作后，tag 变化驱动所有佣兵的技能排序 UI 刷新。tag 值的写入方（服务端何时标记"动作已执行"）客户端未展示。

## 代码引用

### Card.cs — OnTagChanged 处理链（行：3124-3140）
```csharp
else if (tag != GAME_TAG.LETTUCE_ROLE)
{
    if (tag != GAME_TAG.LETTUCE_IS_COMBAT_ACTION_TAKEN &&
        tag - GAME_TAG.LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY > 1)
    {
        goto IL_A24;
    }
    if (!this.CanShowActorVisuals())
    {
        return;
    }
    GameState gameState = GameState.Get();
    LettuceMissionEntity lettuceMissionEntity =
        ((gameState != null) ? gameState.GetGameEntity() : null) as LettuceMissionEntity;
    if (lettuceMissionEntity != null)
    {
        lettuceMissionEntity.UpdateAllMercenaryAbilityOrderBubbleText(false);
    }
    using (List<int>.Enumerator enumerator2 =
        this.m_entity.GetLettuceAbilityEntityIDs().GetEnumerator())
    ...
```

`LETTUCE_IS_COMBAT_ACTION_TAKEN` 与 `LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY` 共享 OnTagChanged 处理分支——两个 tag 变化时都触发 `UpdateAllMercenaryAbilityOrderBubbleText`，刷新佣兵技能排序的 UI 气泡。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_ABILITY_TILE_VISUAL_SELF_ONLY | 1669 | 同属 OnTagChanged 处理分支——两者共享 `UpdateAllMercenaryAbilityOrderBubbleText` 调用 |
| LETTUCE_ROLE | 1667 | OnTagChanged 链中 LETTUCE_IS_COMBAT_ACTION_TAKEN 的相邻前置判断——LETTUCE_ROLE 走独立处理路径 |
| LETTUCE_ABILITY_TILE_VISUAL_ALL_VISIBLE | 1671 | 推测同属佣兵战纪技能 UI 系统——tag 编号接近（1668/1669/1671），但无直接代码引用证明系统级关联 |

## 值语义

**类型**：推测为布尔。0 = 未执行战斗动作，非 0 = 已执行。客户端代码中 tag 变化仅触发 UI 刷新，不读取具体值——值的含义由服务端定义。
