# LETTUCE_SELECTED_ABILITY_QUEUE_ORDER (1991)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [GetTag], 2 files, 3 call sites
> `_query_dbf_tag.py` → 0 records | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（GetTag 存在）

## 机制

LETTUCE_SELECTED_ABILITY_QUEUE_ORDER 是佣兵战纪（Mercenaries）模式中使用的 tag，存储一个数值，表示佣兵**技能在队列中的排序位置**。

此 tag 用于对佣兵的已选技能列表进行排序。在 `LettucePvEMissionEntity` 中，两个卡牌列表（已手动选择技能的佣兵和可自动选择技能的佣兵）都按此 tag 的值排序。排序结果是确定技能执行顺序的依据。

### 值的来源

值由服务端/游戏规则设置——客户端代码仅通过 GetTag 读取数值用于排序。写入方未在客户端代码中暴露。

### 生命周期

推测：在每个回合的技能选择阶段，服务端为每个佣兵的已选技能设置顺序值。排序发生在客户端，但值的设定由服务端控制。

## 代码引用

### Entity.cs — tag 变更处理（行：963）

```csharp
else if (tag != GAME_TAG.LETTUCE_ABILITY_OWNER)
{
    if (tag != GAME_TAG.LETTUCE_SELECTED_ABILITY_QUEUE_ORDER)
    {
        if (tag != GAME_TAG.BACON_PLAYER_NUM_HERO_BUDDIES_GAINED)
        {
            return;
        }
```

在 Entity 的 tag 变更事件处理中，`LETTUCE_SELECTED_ABILITY_QUEUE_ORDER` 被用作分支判断条件。当此 tag 变更时，处理逻辑不会提前 return——说明此 tag 的变更会触发后续的 UI 刷新或其他处理。此引用证明该 tag 的值在对局中可能发生变化（否则不会出现在 tag 变更处理中）。

### LettucePvEMissionEntity.cs — 技能列表排序（行：111-112）

```csharp
list.Sort(delegate(Card c1, Card c2)
{
    int tag = c1.GetEntity().GetTag(GAME_TAG.LETTUCE_SELECTED_ABILITY_QUEUE_ORDER);
    int tag2 = c2.GetEntity().GetTag(GAME_TAG.LETTUCE_SELECTED_ABILITY_QUEUE_ORDER);
    return tag.CompareTo(tag2);
});
list2.Sort(delegate(Card c1, Card c2)
{
    int tag = c1.GetEntity().GetTag(GAME_TAG.ZONE_POSITION);
    int tag2 = c2.GetEntity().GetTag(GAME_TAG.ZONE_POSITION);
    return tag.CompareTo(tag2);
});
```

此代码对两个卡牌列表分别排序：
- `list`（已手动选择技能的佣兵）：按 `LETTUCE_SELECTED_ABILITY_QUEUE_ORDER` 的值升序排列
- `list2`（可自动选择技能的佣兵）：按 `ZONE_POSITION` 的值升序排列

这确认了该 tag 的角色：控制手动选择技能的佣兵的技能执行顺序。数值越小，越先执行。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| LETTUCE_HAS_MANUALLY_SELECTED_ABILITY | 1967 | 同属佣兵技能系统——标记是否手动选择过技能，本 tag 控制手动选择的技能队列顺序 |
| LETTUCE_ABILITY_OWNER | n/a | 在 Entity.cs 的同一个 tag 变更分支中出现，同为佣兵技能系统的 tag |
| ZONE_POSITION | n/a | 在排序逻辑中与本 tag 并列——手动选择技能按本 tag 排序，自动选择按 ZONE_POSITION 排序 |

## 值语义

**类型**：数值（整数，用于排序）

| 值 | 含义 |
|----|------|
| N | 技能队列中的顺序位置，值越小越先执行 |

**dbf**：无 dbf 记录——纯运行时 tag，由游戏规则动态设置。
