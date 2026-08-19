# TRANSFORM (3562)

> **Tier 1** | `_query_tag_index.py` → in_index: true, ref_types: [SetTag], 1 files, 1 call sites
> `_query_dbf_tag.py` → 0 records () | `_query_card_tag.py` → 0 cards
> 🔵 客户端可验证（SetTag 存在）

## 机制

此 tag 在客户端作为视觉状态标记使用，表示一张卡牌正在被"变形"展示。当前唯一的使用场景是卡牌收藏界面中奇利亚斯（Zilliax）的侧边栏（Sideboard）模式切换。

当玩家在收藏界面中查看奇利亚斯并切换到"对局中"（IN_PLAY_ZILLIAX_SIDEBOARD）视觉模式时，客户端通过 `SetTag(TRANSFORM, 1)` 将卡牌 EntityDef 标记为 transform 状态。该标记配合 `SpellType.DEATHREVERSE` 法术特效使用，实现卡牌视觉的变形过渡动画。

此 tag 不涉及对局逻辑，是纯客户端的 UI 动画状态标记。写入方为客户端 `CollectionDraggableCardVisual`，读取方未在当前客户端代码索引中记录（可能由 Spell 系统内部读取或由 Unity 动画状态机消费）。

### 值的来源

客户端运行时设置。在 `CollectionDraggableCardVisual` 中通过 `SetTag` 直接写入值 1。

### 生命周期

极短暂的临时标记——仅在卡牌收藏界面切换视觉模式时设置，随后动画播放完毕后该 EntityDef 实例可能被释放或替换。不影响对局中的数据。

## 代码引用

### CollectionDraggableCardVisual.cs — Zilliax 侧边栏视觉模式切换（行：261）
```csharp
else if (newVisualMode == CollectionDraggableCardVisual.ActorVisualMode.IN_PLAY_ZILLIAX_SIDEBOARD)
{
	this.m_activeActor = this.m_inPlayActor;
	this.m_activeActor.GetEntityDef().SetTag(GAME_TAG.TRANSFORM, 1);
	spellType = SpellType.DEATHREVERSE;
}
```

行 261：设置 `TRANSFORM = 1` 后紧接着指定 `SpellType.DEATHREVERSE`。这触发一个"死亡→重生"式的变形动画法术，用于奇利亚斯卡牌从收藏视图切换到对局侧边栏视图的视觉过渡。

## 关联 tag

无直接关联的 GAME_TAG。代码中与 `SpellType.DEATHREVERSE` 配合使用，但此为法术特效枚举而非 GAME_TAG。

## 值语义

**类型**：布尔

| 值 | 含义 |
|----|------|
| 1 | 卡牌处于 transform 视觉状态（配合变形动画法术使用） |
| 0 或未设置 | 普通状态 |

dbf 无记录——纯运行时客户端 tag，不存储在卡牌数据中。
