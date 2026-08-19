# FAST_BATTLECRY (998)

> **Tier 1** | `_query_tag_index.py` -- in_index: true, ref_types: [HasTag], 2 files, 2 call sites
> `_query_dbf_tag.py` -- 5 records (CARD_TAG 5) | `_query_card_tag.py` -- 5 cards
> 🔵 客户端可验证（HasTag 存在）

## 机制

FAST_BATTLECRY 是一个布尔 tag，标记一张随从卡的战吼（或 combo）动画应该以"快速模式"播放——跳过标准的大卡牌展示动画，直接进入效果处理。这用于那些战吼效果对局流程不重要（或会打断节奏）的卡牌，以加快客户端表现速度。

客户端在两个位置消费此 tag：

1. **PowerProcessor**：在处理战吼效果时，如果来源实体有 FAST_BATTLECRY 且 power block 类型为 POWER，则使用 `CreateFastBigCardFromMetaData` 代替标准的 `CreatePlayedBigCard`，跳过完整的大卡牌动画展示。

2. **PowerSpellController**：在判断是否激活战吼 spell 视觉时（`CanActivateActorBattlecrySpell`），如果实体有 FAST_BATTLECRY，直接返回 false——不播放战吼 spell 动画。

### 值的来源

dbf 静态配置——CARD_TAG 中有 5 条记录，全部值为 1（布尔型）。由卡牌设计师静态标注哪些卡牌应用快速战吼。

### 生命周期

- **写入**：卡牌数据静态配置（dbf CARD_TAG），对局中不变
- **读取**：战吼效果处理时（PowerProcessor）、战吼 spell 激活判断时（PowerSpellController）
- **对局中**：值不变——卡牌出厂的静态属性

## 代码引用

### PowerProcessor.cs — 快速大卡牌展示（行：84）

```csharp
global::Entity sourceEntity = this.m_currentTaskList.GetSourceEntity(true);
HistoryBlock.Type blockType = this.m_currentTaskList.GetBlockType();
if (sourceEntity != null && sourceEntity.HasTag(GAME_TAG.FAST_BATTLECRY) && blockType == HistoryBlock.Type.POWER)
{
    HistoryManager.Get().CreateFastBigCardFromMetaData(entity);
    return;
}
int displayTimeMS = (metaData.Info.Count > 1) ? metaData.Info[1] : 0;
HistoryManager.Get().CreatePlayedBigCard(entity, ..., true, false, displayTimeMS);
```

消费逻辑：在通常创建大卡牌展示动画之前，先检查是否有 FAST_BATTLECRY 标签且 block 类型为 POWER。满足条件则走快速通道（`CreateFastBigCardFromMetaData`），跳过标准动画流程（`CreatePlayedBigCard`）。

### PowerSpellController.cs — 战吼 Spell 抑制（行：197）

```csharp
private bool CanActivateActorBattlecrySpell(Card card)
{
    global::Entity entity = card.GetEntity();
    if (entity.GetZone() != TAG_ZONE.PLAY) { return false; }
    if (entity.HasTag(GAME_TAG.FAST_BATTLECRY)) { return false; }
    Spell actorBattlecrySpell = this.GetActorBattlecrySpell(card);
    return (actorBattlecrySpell != null && ... ) || (... && (entity.HasBattlecry() || ...));
}
```

第二处消费：即使卡牌有战吼，如果 FAST_BATTLECRY 存在，也不激活战吼 spell 动画。这与 PowerProcessor 中的逻辑互补——前者跳过卡牌展示，后者跳过 spell 特效。

## 关联 tag

| Tag | ID | 关联方式 |
|-----|-----|---------|
| BATTLECRY | 218 | FAST_BATTLECRY 修改了战吼的视觉表现（跳过标准动画和 spell 特效），是战吼系统的附属动画控制 tag |
| COMBO | 219 | PowerSpellController 中 `HasCombo()` 与战吼共享 spell 激活逻辑，FAST_BATTLECRY 可能同样影响 combo 动画 |

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 0 | 标准战吼动画（默认） |
| 1 | 快速战吼——跳过大卡牌动画和战吼 spell 特效 |

dbf CARD_TAG 中 5 条记录，5 张不同的卡牌，全部值 1。均为静态标注的快速战吼卡牌。
