# FORGE_REVEALED (3070)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 3 files, 3 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

FORGE_REVEALED 标记一张"锻造"卡牌在隐藏后已被揭示（revealed）。在酒馆战棋等对局模式中，对手手中的锻造卡牌是隐藏的（对手看不到），但某些条件下锻造卡牌会被揭示给对手看到。FORGE_REVEALED 就是揭示状态的标记。

消费场景：

**Entity.IsHiddenForge()**：判断锻造卡牌是否处于隐藏状态。条件为：卡牌可锻造（`IsForgeable()`）或已有 FORGE_REVEALED tag，且卡牌处于隐藏状态（`IsHidden()`），且由隐藏方玩家控制（`IsControlledByConcealedPlayer()`）。FORGE_REVEALED 让已被揭示但仍在隐藏方手中的锻造卡牌能正确进入"隐藏锻造"状态。

**HistoryInfo.CanDuplicateEntity()**：决定历史记录中的隐藏实体是否可以被复制显示。条件包含一个 OR 链——如果实体是秘密（secret）、或拥有 FORGE_REVEALED、或拥有 SHATTERED、或拥有 PREPARE_REVEALED，则允许复制。这确保被揭示的锻造卡牌在历史记录中能正确展示给对手。

**Card tag 变更**：FORGE_REVEALED tag 变化时触发 `UpdateAllComponents(true)`——刷新卡牌的全部视觉组件（可能是因为揭示状态改变影响卡牌外观）。

FORGE_REVEALED、PREPARE_REVEALED 和 SHATTERED 是炉石设计的三种并行机制——分别为 Forge/Prepare/Shatter 三种"可操作隐藏卡牌"提供揭示状态标记。在 `Entity.cs` 中三者的 `IsHidden*()` 方法结构完全对称（IsHiddenForge/IsHiddenPrepare/IsHiddenShatter），在 `CanDuplicateEntity()` 中共用同一 OR 条件。

dbf 中无记录——这是一个纯运行时 tag。

### 值的来源

推测由服务端在锻造卡牌被揭示时写入实体。客户端仅消费（HasTag 检查）。写入方未在客户端代码中。

### 生命周期

锻造卡牌在隐藏状态下被某些游戏事件揭示时，服务端设置 FORGE_REVEALED tag。随后在 `IsHiddenForge()` 和 `CanDuplicateEntity()` 中被读取。清除逻辑未在客户端代码中。

## 代码引用

### Entity.cs — `IsHiddenForge()`（行：3863-3866）

```csharp
public bool IsHiddenForge()
{
    return (base.IsForgeable() || base.HasTag(GAME_TAG.FORGE_REVEALED)) && this.IsHidden() && this.IsControlledByConcealedPlayer();
}
```

消费代码：三个条件同时满足时返回 true——(1) 卡牌可锻造或已揭示，(2) 卡牌处于隐藏状态，(3) 由隐藏方玩家控制。FORGE_REVEALED 的存在使已被揭示的锻造卡牌能继续被识别为"隐藏的锻造卡牌"。

### HistoryInfo.cs — `CanDuplicateEntity()`（行：75）

```csharp
return this.m_originalEntity != null && this.m_originalEntity.GetLoadState() == Entity.LoadState.DONE && (isEndOfHistory || !this.m_dontDuplicateUntilEnd) && (!this.m_originalEntity.IsHidden() || (GameUtils.IsEntityHiddenAfterCurrentTasklist(this.m_originalEntity) && (this.m_originalEntity.IsSecret() || (this.m_originalEntity.HasTag(GAME_TAG.FORGE_REVEALED) || this.m_originalEntity.HasTag(GAME_TAG.SHATTERED) || this.m_originalEntity.HasTag(GAME_TAG.PREPARE_REVEALED)) || duplicateHiddenNonSecret)));
```

消费代码：复杂的 OR 条件——隐藏实体可以被复制（duplicate）到历史记录中，如果它是秘密、或拥有 FORGE_REVEALED/SHATTERED/PREPARE_REVEALED 之一。FORGE_REVEALED 确保被揭示的锻造卡牌在历史记录中正确展示给对手。

### Card.cs — tag 变更触发视觉刷新（行：3258）

```csharp
else if (tag != GAME_TAG.FORGE_REVEALED)
{
    if (tag != GAME_TAG.LAUNCHPAD)
    {
        if (tag != GAME_TAG.BACON_IS_POTENTIAL_TRINKET)
        {
            goto IL_A24;
        }
```

消费代码：在 Card 的 tag 变更处理 switch 中，FORGE_REVEALED 变化时落入 `UpdateAllComponents(true)` 分支（在 `else if` 的上层）——刷新卡牌全部视觉组件以反映揭示状态变化。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| FORGE | 2785 | 锻造关键词——拥有 FORGE 的卡牌才可以被锻造和揭示。`IsHiddenForge()` 中 `IsForgeable()` 检查与 FORGE_REVEALED 并列 |
| PREPARE_REVEALED | 4459 | 同 `CanDuplicateEntity()` 代码块——相同的隐藏实体揭示机制，用于"Prepare"类型的卡牌 |
| SHATTERED | 4240 | 同 `CanDuplicateEntity()` 代码块——相同的隐藏实体揭示机制，用于"Shatter"类型的卡牌。GAME_TAG.cs 行 2225，紧接 `SHATTER = 4239` 之后自动递增 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 锻造卡牌已被揭示——允许在历史记录中复制显示，进入 IsHiddenForge 状态 |
| 0 / 无此 tag | 锻造卡牌未被揭示——隐藏状态保持 |
