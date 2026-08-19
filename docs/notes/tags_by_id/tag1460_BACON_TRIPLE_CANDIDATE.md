# BACON_TRIPLE_CANDIDATE (1460)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [HasTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证

## 机制

此 tag 标记一个酒馆战棋随从在当前发现阶段是否可凑成三连。客户端在 `ChoiceCardMgr` 中发现阶段遍历可选随从时，检查该 tag 是否为 true，若为 true 则播放 `BACON_TRIPLE_CANDIDATE` 法术特效（金色闪烁动画），提示玩家选择该随从即可完成三连。

该 tag 的值由服务端写入、客户端只读。dbf 无静态配置记录，为纯运行时标记。tag 在发现阶段结束后何时重置，客户端代码未暴露——推测由服务端在每个发现阶段开始时重新评估并设置。

同一代码块中还有三个并行检查的 tag：`BACON_PAIR_CANDIDATE`（对子候选）、`BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE`（双人模式三连候选）、`BACON_DUO_PAIR_CANDIDATE_TEAMMATE`（双人模式对子候选）。它们互相独立——一个随从可能同时满足多个条件，各自触发对应的特效。前置检查 `BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX` 若为 true 则跳过全部四个特效。

## 代码引用

### ChoiceCardMgr.cs — 三连特效触发（行：1486-1514）

```csharp
if (choiceStateForPlayer != null)
{
    Entity entity2 = GameState.Get().GetEntity(choiceStateForPlayer.m_sourceEntityId);
    if (entity2 != null)
    {
        flag3 = !entity2.HasTag(GAME_TAG.BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX);
    }
}
if (flag3)
{
    if (entity.HasTag(GAME_TAG.BACON_TRIPLE_CANDIDATE))
    {
        actor.ActivateSpellBirthState(SpellType.BACON_TRIPLE_CANDIDATE);
    }
    if (entity.HasTag(GAME_TAG.BACON_PAIR_CANDIDATE))
    {
        actor.ActivateSpellBirthState(SpellType.BACON_PAIR_CANDIDATE);
    }
    if (entity.HasTag(GAME_TAG.BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE))
    {
        actor.ActivateSpellBirthState(SpellType.BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE);
    }
    if (entity.HasTag(GAME_TAG.BACON_DUO_PAIR_CANDIDATE_TEAMMATE))
    {
        actor.ActivateSpellBirthState(SpellType.BACON_DUO_PAIR_CANDIDATE_TEAMMATE);
    }
}
```

消费代码位于 `ChoiceCardMgr` 中，在发现阶段遍历可选随从时，为每个随从检查该 tag 以决定是否播放三连候选视觉特效。`BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX` tag 作为前置抑制开关——若为 true 则跳过全部四个候选特效。

### GAME_TAG.cs — 枚举定义（行：1689）

```csharp
BACON_TRIPLE_CANDIDATE = 1460,
```

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BACON_PAIR_CANDIDATE | 3031 | 同一代码块中的对子候选标记，触发对应特效 |
| BACON_DUO_TRIPLE_CANDIDATE_TEAMMATE | 3145 | 同一代码块中的双人模式三连候选标记 |
| BACON_DUO_PAIR_CANDIDATE_TEAMMATE | -- | 同一代码块中的双人模式对子候选标记 |
| BACON_DONT_SHOW_PAIR_TRIPLE_DISCOVER_VFX | 3661 | 前置抑制开关，为 true 时跳过所有候选特效 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 非三连候选 |
| 1 | 是三连候选，可触发金色特效 |

dbf 无记录——纯运行时 tag，服务端写入、客户端只读。tag 在发现阶段结束后何时重置，客户端代码未暴露。
